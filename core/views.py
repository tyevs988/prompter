import json
import os
import uuid

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db.models import Avg, Count
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Prompt, PromptRating, Subscription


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
        Prompt.objects.create(prompt_id="prompt-2", name="Support triage", text="You are a support triage specialist. Classify urgency as low, medium, or high. Explain the decision in one sentence and provide a concrete next action.", version=2, active=True, category="Support", difficulty="Intermediate")
    for name, text, category, difficulty in TEMPLATES:
        if name not in existing_names:
            Prompt.objects.create(prompt_id=f"prompt-template-{uuid.uuid4()}", name=name, text=text, version=1, category=category, difficulty=difficulty)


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


def subscription_json(user):
    if not user or not user.is_authenticated:
        return {"plan": "free", "status": "inactive"}
    subscription, _ = Subscription.objects.get_or_create(user=user)
    return {"plan": subscription.plan, "status": subscription.status}


def home(request):
    ensure_seed_data()
    return render(request, "index.html")


@require_http_methods(["GET"])
def state(request):
    ensure_seed_data()
    user = None
    if request.user.is_authenticated:
        user = {
            "id": request.user.id,
            "name": request.user.get_full_name() or request.user.username,
            "email": request.user.email,
        }
    return JsonResponse({
        "prompts": [prompt_json(prompt, request) for prompt in Prompt.objects.all()],
        "user": user,
        "subscription": subscription_json(request.user),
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
    Subscription.objects.create(user=user)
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
    category = body.get("category") if body.get("category") in {choice[0] for choice in Prompt.CATEGORY_CHOICES} else "General"
    difficulty = body.get("difficulty") if body.get("difficulty") in {choice[0] for choice in Prompt.DIFFICULTY_CHOICES} else "Intermediate"
    versions = Prompt.objects.filter(name=name)
    latest = versions.order_by("-version").first()
    next_version = (latest.version + 1) if latest else 1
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


@csrf_exempt
@require_http_methods(["POST"])
def checkout(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Sign in before choosing a plan."}, status=401)
    body = read_json(request)
    plan = str(body.get("plan") if body else "pro").lower()
    if plan not in {"pro", "team"}:
        return JsonResponse({"error": "Choose a valid paid plan."}, status=400)
    secret_key = os.environ.get("STRIPE_SECRET_KEY")
    price_id = os.environ.get("STRIPE_PRO_PRICE_ID") if plan == "pro" else os.environ.get("STRIPE_TEAM_PRICE_ID")
    if not secret_key or not price_id:
        return JsonResponse({
            "configured": False,
            "error": "Billing is not configured yet.",
            "message": "This deployment needs STRIPE_SECRET_KEY and the matching Stripe price ID."
        }, status=503)
    try:
        import stripe
        stripe.api_key = secret_key
        subscription, _ = Subscription.objects.get_or_create(user=request.user)
        if not subscription.stripe_customer_id:
            customer = stripe.Customer.create(email=request.user.email, name=request.user.get_full_name())
            subscription.stripe_customer_id = customer.id
            subscription.save(update_fields=["stripe_customer_id"])
        session = stripe.checkout.Session.create(
            mode="subscription",
            customer=subscription.stripe_customer_id,
            line_items=[{"price": price_id, "quantity": 1}],
            success_url=f"{request.build_absolute_uri('/')}?billing=success",
            cancel_url=f"{request.build_absolute_uri('/')}?billing=canceled",
        )
        return JsonResponse({"configured": True, "checkoutUrl": session.url})
    except Exception as error:
        return JsonResponse({"configured": True, "error": "Unable to start checkout.", "detail": str(error)}, status=502)
