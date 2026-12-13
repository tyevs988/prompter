import hashlib
import json
import uuid
from datetime import timedelta

from django.contrib.auth import authenticate, login, logout, get_user_model
from django.db.models import Avg, Count
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Evaluation, EvaluationResult, Prompt, PromptRating


MODELS = [
    {"id": "gpt-4.1", "name": "GPT-4.1", "provider": "OpenAI", "color": "#ff6b35"},
    {"id": "claude-3.7", "name": "Claude 3.7", "provider": "Anthropic", "color": "#c084fc"},
    {"id": "gemini-2.5", "name": "Gemini 2.5", "provider": "Google", "color": "#4ade80"},
    {"id": "llama-4", "name": "Llama 4 Maverick", "provider": "Meta", "color": "#60a5fa"},
]

TEMPLATES = [
    ("Writing assistant", "Improve the following text for clarity, tone, and flow. Preserve the original meaning, remove repetition, and keep the result concise. If the audience or goal is unclear, ask one targeted clarifying question first.", "Writing", "Beginner"),
    ("Code reviewer", "Review the code below for correctness, security, performance, and maintainability. Identify only actionable issues, explain their impact, and provide a focused fix. Separate blockers from suggestions and note any assumptions.", "Engineering", "Advanced"),
    ("SQL query writer", "Write a safe, efficient SQL query for the request below. Identify any assumptions, use explicit joins, avoid ambiguous names, and briefly explain the query's key steps. Do not alter or delete data unless explicitly requested.", "Data", "Intermediate"),
    ("Meeting summarizer", "Summarize the meeting notes into decisions, open questions, risks, and next actions. Use a concise table or bullets. Attribute action items to owners and include deadlines when present.", "Productivity", "Beginner"),
    ("Data analyst", "Analyze the provided dataset or metrics. Identify the most important trends, anomalies, and likely drivers. State the evidence for each conclusion and suggest a practical next analysis.", "Data", "Advanced"),
    ("Interview questioner", "Act as an experienced interviewer for the target role. Ask one relevant question at a time, adapt follow-up questions to the candidate's answers, and give brief, constructive feedback after each response.", "Education", "Intermediate"),
    ("Product requirements", "Turn the rough product idea into a practical requirements brief. Include goals, target users, key use cases, in-scope behavior, out-of-scope items, success metrics, constraints, and open decisions.", "Product", "Intermediate"),
    ("Test case generator", "Generate a prioritized set of test cases for the feature below. Cover happy paths, edge cases, validation failures, permissions, integrations, and recovery behavior. Format each case with setup, steps, and expected result.", "Engineering", "Intermediate"),
    ("Content editor", "Edit the draft for grammar, structure, factual ambiguity, and audience fit. Preserve the author's voice. First show the revised copy, then provide a short list of substantive changes.", "Writing", "Beginner"),
    ("Customer response", "Draft a calm, empathetic customer response to the situation below. Acknowledge the impact, explain the next step clearly, avoid unsupported promises, and end with a specific question or action.", "Support", "Beginner"),
    ("Socratic tutor", "Teach the topic through guided questions rather than giving the answer immediately. Adapt difficulty to the learner's responses, provide one hint at a time, and explain the concept once understanding is demonstrated.", "Education", "Intermediate"),
    ("Release note writer", "Convert the change summary into concise release notes. Group updates under Improvements, Fixes, and Breaking Changes. Use plain language, mention affected users, and include migration steps when needed.", "Product", "Beginner"),
    ("Research synthesizer", "Synthesize the supplied sources into an evidence-led summary. Separate established findings from assumptions, note disagreement or uncertainty, and cite each source for material claims.", "Research", "Advanced"),
    ("Job description", "Create a clear, inclusive job description for the role below. Include responsibilities, essential qualifications, preferred qualifications, success outcomes, and a concise team description. Avoid unnecessary credentials or jargon.", "Product", "Intermediate"),
]


def ensure_seed_data():
    existing_names = set(Prompt.objects.values_list("name", flat=True))
    if not existing_names:
        Prompt.objects.create(prompt_id="prompt-1", name="Support triage", text="Classify the customer message by urgency and return a concise next action.", version=1, active=False, category="Support", difficulty="Beginner")
        active = Prompt.objects.create(prompt_id="prompt-2", name="Support triage", text="You are a support triage specialist. Classify urgency as low, medium, or high. Explain the decision in one sentence and provide a concrete next action.", version=2, active=True, category="Support", difficulty="Intermediate")
    else:
        active = Prompt.objects.filter(name="Support triage", active=True).first()

    for name, text, category, difficulty in TEMPLATES:
        if name not in existing_names:
            Prompt.objects.create(prompt_id=f"prompt-template-{uuid.uuid4()}", name=name, text=text, version=1, category=category, difficulty=difficulty)

    if not Evaluation.objects.exists():
        now = timezone.now()
        seed_evaluations = [
            (now - timedelta(days=2), 91.4, 1840, [(94.2, 1650, 96), (92.8, 1820, 92), (88.6, 1540, 88), (90.1, 2350, 90)]),
            (now - timedelta(days=5), 87.1, 2080, [(89.4, 1940, 92), (88.1, 2100, 88), (84.7, 1880, 84), (86.2, 2400, 86)]),
            (now - timedelta(days=8), 81.8, 2240, [(84.6, 2070, 84), (82.9, 2260, 84), (79.3, 2050, 78), (80.4, 2580, 80)]),
        ]
        for index, (created, score, latency, results) in enumerate(seed_evaluations):
            evaluation = Evaluation.objects.create(
                evaluation_id=f"eval-seed-{index + 1}",
                prompt=active,
                prompt_name="Support triage",
                prompt_version=2 if index < 2 else 1,
                test_count=24,
                avg_latency=latency,
                avg_score=score,
            )
            Evaluation.objects.filter(pk=evaluation.pk).update(created_at=created)
            evaluation.refresh_from_db()
            for model, (model_score, model_latency, pass_rate) in zip(MODELS, results):
                EvaluationResult.objects.create(evaluation=evaluation, model_id=model["id"], score=model_score, latency=model_latency, pass_rate=pass_rate)


def home(request):
    ensure_seed_data()
    return render(request, "index.html")


def prompt_json(prompt, request=None):
    aggregate = prompt.ratings.aggregate(rating=Avg("rating"), count=Count("id"))
    user_rating = None
    if request and request.user.is_authenticated:
        user_rating = prompt.ratings.filter(user=request.user).values_list("rating", flat=True).first()
    return {
        "id": prompt.prompt_id,
        "name": prompt.name,
        "text": prompt.text,
        "version": prompt.version,
        "active": prompt.active,
        "category": prompt.category,
        "difficulty": prompt.difficulty,
        "rating": round(float(aggregate["rating"] or 0), 1),
        "ratingCount": aggregate["count"] or 0,
        "userRating": user_rating,
        "updatedAt": prompt.updated_at.isoformat(),
    }


def evaluation_json(evaluation):
    return {
        "id": evaluation.evaluation_id,
        "promptId": evaluation.prompt.prompt_id if evaluation.prompt else None,
        "promptName": evaluation.prompt_name,
        "promptVersion": evaluation.prompt_version,
        "createdAt": evaluation.created_at.isoformat(),
        "status": evaluation.status,
        "testCount": evaluation.test_count,
        "avgLatency": evaluation.avg_latency,
        "avgScore": evaluation.avg_score,
        "results": [{"modelId": result.model_id, "score": result.score, "latency": result.latency, "passRate": result.pass_rate} for result in evaluation.results.all()],
    }


@require_http_methods(["GET"])
def state(request):
    ensure_seed_data()
    user = None
    if request.user.is_authenticated:
        user = {"id": request.user.id, "name": request.user.get_full_name() or request.user.username, "email": request.user.email}
    return JsonResponse({
        "prompts": [prompt_json(prompt, request) for prompt in Prompt.objects.all()],
        "evaluations": [evaluation_json(evaluation) for evaluation in Evaluation.objects.all()],
        "models": MODELS,
        "user": user,
    })


def read_json(request):
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return None


@csrf_exempt
@require_http_methods(["POST"])
def register(request):
    body = read_json(request)
    if body is None:
        return JsonResponse({"error": "Invalid JSON."}, status=400)
    name = str(body.get("name") or "").strip()[:80]
    email = str(body.get("email") or "").strip().lower()[:200]
    password = str(body.get("password") or "")
    if len(name) < 2:
        return JsonResponse({"error": "Enter a name with at least 2 characters."}, status=400)
    if "@" not in email or "." not in email:
        return JsonResponse({"error": "Enter a valid email address."}, status=400)
    if len(password) < 8:
        return JsonResponse({"error": "Password must be at least 8 characters."}, status=400)
    User = get_user_model()
    if User.objects.filter(email__iexact=email).exists():
        return JsonResponse({"error": "An account already exists for that email."}, status=409)
    user = User.objects.create_user(username=email, email=email, password=password, first_name=name)
    login(request, user)
    return JsonResponse({"id": user.id, "name": name, "email": email}, status=201)


@csrf_exempt
@require_http_methods(["POST"])
def login_view(request):
    body = read_json(request)
    if body is None:
        return JsonResponse({"error": "Invalid JSON."}, status=400)
    email = str(body.get("email") or "").strip().lower()
    password = str(body.get("password") or "")
    user = authenticate(request, username=email, password=password)
    if user is None:
        return JsonResponse({"error": "Email or password is incorrect."}, status=401)
    login(request, user)
    return JsonResponse({"id": user.id, "name": user.get_full_name() or user.username, "email": user.email})


@csrf_exempt
@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    return JsonResponse({"ok": True})


@csrf_exempt
@require_http_methods(["POST"])
def create_prompt(request):
    body = read_json(request)
    if body is None:
        return JsonResponse({"error": "Invalid JSON."}, status=400)
    name = str(body.get("name") or "Untitled prompt").strip()[:200]
    text = str(body.get("text") or "").strip()
    if not name or not text:
        return JsonResponse({"error": "Name and prompt text are required."}, status=400)
    if len(text) > 100000:
        return JsonResponse({"error": "Prompt text must be 100,000 characters or fewer."}, status=400)
    category_choices = {choice[0] for choice in Prompt.CATEGORY_CHOICES}
    difficulty_choices = {choice[0] for choice in Prompt.DIFFICULTY_CHOICES}
    category = body.get("category") if body.get("category") in category_choices else "General"
    difficulty = body.get("difficulty") if body.get("difficulty") in difficulty_choices else "Intermediate"
    versions = Prompt.objects.filter(name=name)
    version = versions.order_by("-version").first()
    next_version = (version.version + 1) if version else 1
    versions.update(active=False)
    prompt = Prompt.objects.create(prompt_id=f"prompt-{uuid.uuid4()}", name=name, text=text, version=next_version, active=True, category=category, difficulty=difficulty)
    return JsonResponse(prompt_json(prompt, request), status=201)


@csrf_exempt
@require_http_methods(["POST"])
def activate_prompt(request, prompt_id):
    try:
        prompt = Prompt.objects.get(prompt_id=prompt_id)
    except Prompt.DoesNotExist:
        return JsonResponse({"error": "Prompt not found."}, status=404)
    Prompt.objects.filter(name=prompt.name).update(active=False)
    prompt.active = True
    prompt.save(update_fields=["active"])
    return JsonResponse(prompt_json(prompt, request))


@csrf_exempt
@require_http_methods(["POST"])
def rate_prompt(request, prompt_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Sign in to rate prompts."}, status=401)
    try:
        prompt = Prompt.objects.get(prompt_id=prompt_id)
    except Prompt.DoesNotExist:
        return JsonResponse({"error": "Prompt not found."}, status=404)
    body = read_json(request)
    if body is None:
        return JsonResponse({"error": "Invalid JSON."}, status=400)
    try:
        rating = int(body.get("rating"))
    except (TypeError, ValueError):
        rating = 0
    if rating < 1 or rating > 5:
        return JsonResponse({"error": "Rating must be between 1 and 5."}, status=400)
    PromptRating.objects.update_or_create(prompt=prompt, user=request.user, defaults={"rating": rating})
    aggregate = prompt.ratings.aggregate(rating=Avg("rating"), count=Count("id"))
    return JsonResponse({"rating": round(float(aggregate["rating"] or 0), 1), "ratingCount": aggregate["count"] or 0, "userRating": rating})


def metric_for(model_id, prompt_text):
    seed = int(hashlib.sha256((model_id + prompt_text).encode()).hexdigest()[:8], 16)
    model_index = next(index for index, model in enumerate(MODELS) if model["id"] == model_id)
    bases = [91, 88, 85, 83]
    score = min(99, bases[model_index] + (seed % 7) - 2)
    latency = [1500, 1720, 1450, 2200][model_index] + (seed % 400)
    pass_rate = max(70, round(score - ((seed >> 3) % 5)))
    return {"modelId": model_id, "score": round(float(score), 1), "latency": latency, "passRate": pass_rate}


@csrf_exempt
@require_http_methods(["POST"])
def evaluate(request):
    body = read_json(request)
    if body is None:
        return JsonResponse({"error": "Invalid JSON."}, status=400)
    prompt_text = str(body.get("promptText") or "").strip()
    if not prompt_text:
        return JsonResponse({"error": "Prompt text is required."}, status=400)
    if len(prompt_text) > 100000:
        return JsonResponse({"error": "Prompt text must be 100,000 characters or fewer."}, status=400)
    allowed = {model["id"] for model in MODELS}
    selected = list(dict.fromkeys(model_id for model_id in body.get("modelIds", []) if model_id in allowed)) if isinstance(body.get("modelIds"), list) else []
    if not selected:
        return JsonResponse({"error": "Select at least one supported model."}, status=400)
    try:
        test_count = max(1, min(100, int(body.get("testCount", 24))))
    except (TypeError, ValueError):
        test_count = 24
    prompt_name = str(body.get("promptName") or "Untitled prompt").strip()[:200] or "Untitled prompt"
    try:
        prompt_version = max(1, int(body.get("promptVersion") or 1))
    except (TypeError, ValueError):
        prompt_version = 1
    results = [metric_for(model_id, prompt_text) for model_id in selected]
    avg_latency = round(sum(result["latency"] for result in results) / len(results))
    avg_score = round(sum(result["score"] for result in results) / len(results), 1)
    prompt = Prompt.objects.filter(prompt_id=body.get("promptId")).first() if body.get("promptId") else None
    evaluation = Evaluation.objects.create(evaluation_id=f"eval-{uuid.uuid4()}", prompt=prompt, prompt_name=prompt_name, prompt_version=prompt_version, test_count=test_count, avg_latency=avg_latency, avg_score=avg_score)
    for result in results:
        EvaluationResult.objects.create(evaluation=evaluation, model_id=result["modelId"], score=result["score"], latency=result["latency"], pass_rate=result["passRate"])
    return JsonResponse(evaluation_json(evaluation), status=201)


@require_http_methods(["DELETE"])
def delete_evaluation(request, evaluation_id):
    deleted, _ = Evaluation.objects.filter(evaluation_id=evaluation_id).delete()
    if not deleted:
        return JsonResponse({"error": "Evaluation not found."}, status=404)
    return JsonResponse({"ok": True})
