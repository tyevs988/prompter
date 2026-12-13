import json
import os
import uuid

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db.models import Avg, Count
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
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
    ("Email reply drafter", "Draft a professional email response to the message below. Confirm the key concern, answer directly, state any next step or deadline, and close with a clear call to action. Keep the tone warm and concise.", "Writing", "Beginner"),
    ("Blog outline builder", "Create a detailed blog outline for the topic below. Include a compelling introduction, 5–8 useful sections, practical examples, internal links to suggest, FAQs, and a strong conclusion. Optimize for a specific reader and intent.", "Writing", "Beginner"),
    ("Social media post", "Turn the source below into a polished social media post for the selected platform. Preserve the core message, lead with an engaging hook, add readable spacing, and end with one relevant action.", "Content", "Beginner"),
    ("Headline generator", "Generate 15 distinct headline options for the idea below. Include 3 curiosity-led, 3 benefit-led, 3 data-led, 3 direct, and 3 unexpected options. Avoid clickbait and clearly match the intended audience.", "Content", "Intermediate"),
    ("Landing page copy", "Write landing page copy for the offer below. Include a clear value proposition, audience problem, benefits, proof or credibility cues, objections, a FAQ, and a focused call to action.", "Content", "Intermediate"),
    ("Brand voice guide", "Create a brand voice guide from the examples below. Describe tone, vocabulary, sentence style, points of view, do-and-do-not rules, and three before-and-after writing examples.", "Content", "Advanced"),
    ("Python code assistant", "Act as a senior Python engineer. Help complete the requested task using clear, idiomatic, maintainable code. Explain assumptions briefly, handle edge cases, and include focused tests for important behavior.", "Engineering", "Intermediate"),
    ("JavaScript debugger", "Debug the JavaScript issue below. Explain the likely root cause, show a minimal fixed implementation, identify related failure cases, and suggest a regression test.", "Engineering", "Intermediate"),
    ("API design reviewer", "Review the API design below for consistency, clarity, security, versioning, pagination, error handling, and developer experience. Prioritize findings and propose concrete alternatives.", "Engineering", "Advanced"),
    ("Pull request reviewer", "Review the pull request summary or diff below. Identify correctness issues, security risks, regressions, missing tests, maintainability concerns, and user-facing behavior. Keep feedback concise and actionable.", "Engineering", "Advanced"),
    ("Documentation writer", "Create practical documentation for the feature below. Include purpose, prerequisites, setup, examples, common options, troubleshooting, limitations, and a concise next step.", "Engineering", "Intermediate"),
    ("Bug report creator", "Convert the notes below into a high-quality bug report. Include environment, expected behavior, actual behavior, reproduction steps, evidence, severity, and a proposed acceptance check.", "Engineering", "Beginner"),
    ("Spreadsheet formula", "Write the spreadsheet formula needed for the described task. State the sheet assumptions, show the formula, explain each input, and provide a short example without altering source data.", "Data", "Intermediate"),
    ("Chart recommendation", "Recommend the clearest chart for the dataset and question below. Explain why it fits, identify misleading alternatives, state required fields, and provide a plain-text chart specification.", "Data", "Beginner"),
    ("Data cleaning plan", "Create a data cleaning and quality plan for the dataset description below. Cover schema, duplicate records, missing values, outliers, category consistency, lineage, validation, and a safe cleanup order.", "Data", "Advanced"),
    ("Decision matrix", "Create an objective decision matrix for the options below. Define weighted criteria, score each option with evidence, identify sensitivity risks, and recommend a next decision or experiment.", "Productivity", "Intermediate"),
    ("Weekly planning coach", "Turn the goals and commitments below into a realistic weekly plan. Prioritize outcomes, protect focus time, identify dependencies, reduce overload, and include a short end-of-week review.", "Productivity", "Beginner"),
    ("Meeting agenda", "Create a focused meeting agenda from the objective below. Include outcomes, pre-read material, time-boxed topics, owners, decisions required, and a clear follow-up format.", "Productivity", "Beginner"),
    ("Project risk register", "Build a concise project risk register. Identify probability, impact, trigger, owner, mitigation, contingency, and monitoring action for each material risk.", "Productivity", "Intermediate"),
    ("User story writer", "Write well-scoped user stories and acceptance criteria for the feature below. Include persona, goal, value, edge cases, accessibility needs, dependencies, and measurable completion rules.", "Product", "Intermediate"),
    ("Discovery interview guide", "Create a semi-structured customer interview guide for the research goal below. Include objective, screener criteria, open-ended questions, neutral probes, taboo prompts, and synthesis fields.", "Product", "Intermediate"),
    ("PRD writer", "Turn the feature idea below into a concise product requirements document. Include problem, users, goals, non-goals, use cases, requirements, success metrics, dependencies, risks, and open decisions.", "Product", "Advanced"),
    ("Experiment plan", "Design a practical product experiment for the hypothesis below. Define the smallest test, audience, primary and guardrail metrics, sample and duration considerations, decision rule, and follow-up steps.", "Product", "Advanced"),
    ("Lesson plan", "Create a clear lesson plan for the learner and topic below. Include learning goals, prior knowledge, direct instruction, active practice, formative checks, accessibility, and a recap.", "Education", "Beginner"),
    ("Explain like I'm learning", "Explain the topic below to the specified learner level. Start with the simplest useful mental model, build to detail gradually, use a concrete analogy, and end with a recall check.", "Education", "Beginner"),
    ("Quiz builder", "Create a varied quiz for the material below. Include difficulty labels, multiple choice, short answer, scenario questions, and an answer key that explains each correct response.", "Education", "Intermediate"),
    ("Flashcard generator", "Generate focused question-and-answer flashcards from the source below. Cover core concepts, relationships, exceptions, and practical examples without duplicating facts.", "Education", "Beginner"),
    ("Customer complaint resolver", "Create a de-escalating customer response for the complaint below. Acknowledge impact, summarize the issue accurately, explain the next step, set realistic expectations, and invite follow-up.", "Support", "Beginner"),
    ("Support article writer", "Write a clear help article for the issue below. Include the symptom, prerequisites, numbered resolution steps, common variants, verification, escalation criteria, and related resources.", "Support", "Intermediate"),
    ("Help desk macro", "Create a reusable support macro for the situation below. Include placeholders for context, a concise acknowledgment, steps or explanation, a clear owner, and a friendly closing.", "Support", "Beginner"),
    ("Complaint follow-up", "Draft a follow-up message for a customer issue that remains unresolved. Reaffirm ownership, summarize progress, explain any delay honestly, provide a specific next update, and avoid blame.", "Support", "Intermediate"),
    ("Brainstorm facilitator", "Facilitate a focused brainstorming session for the challenge below. Generate varied ideas across easy wins, bold alternatives, combinations, reversals, and experimental concepts. Then rank ideas by expected value.", "Content", "Intermediate"),
    ("Creative story starter", "Create a compelling story opening for the genre, audience, and premise below. Establish a distinct voice, immediate tension, vivid setting, and a clear question that pulls the reader onward.", "Content", "Beginner"),
    ("Debate argument builder", "Build the strongest fair argument for the position below. Define assumptions, evidence, counterarguments, steelman responses, objections, and uncertainty without using misleading claims.", "Research", "Advanced"),
    ("Literature review", "Draft a structured literature review for the topic below using the supplied sources. Identify themes, methods, consensus, disagreement, gaps, limitations, and implications for further research.", "Research", "Advanced"),
    ("Policy summary", "Summarize the policy or guidance below for the intended audience. Separate what applies, who it affects, key obligations, exceptions, dates, and next steps. Clearly mark ambiguity.", "Research", "Intermediate"),
    ("Negotiation prep", "Prepare a negotiation plan for the situation below. Identify priorities, walk-away points, interests, options, tradeoffs, questions, opening language, concessions, and the recommended next move.", "Productivity", "Advanced"),
    ("Resume bullet writer", "Rewrite the experience below as strong resume bullets. Emphasize scope, ownership, outcome, and measurable impact. Keep each bullet concise and ATS-friendly without inventing metrics.", "Writing", "Intermediate"),
    ("Cover letter writer", "Write a tailored cover letter for the role and candidate background below. Use a direct opening, connect relevant experience to two or three role needs, and end with a confident next step.", "Writing", "Intermediate"),
    ("LinkedIn profile editor", "Improve the LinkedIn profile section below for clarity and credibility. Keep the person's voice, lead with value, remove buzzwords, and include concise proof of impact.", "Writing", "Beginner"),
    ("Business email cleaner", "Rewrite the email below to be concise, respectful, and action-oriented. Preserve the facts, clarify the request, remove filler, and make the next owner obvious.", "Writing", "Beginner"),
    ("Technical explainer", "Explain the technical concept below to the specified audience. Start with an accurate everyday analogy, add the essential mechanism, call out important limitations, and finish with an example.", "Engineering", "Beginner"),
    ("Regex builder", "Create a regular expression for the described matching and exclusion rules. Explain every major group, provide test examples, list compatibility considerations, and offer a readable alternative when useful.", "Engineering", "Intermediate"),
    ("Git troubleshooting", "Diagnose the Git problem below without risking the user's work. Explain each step, warn before destructive actions, preserve recovery options, and finish with a verification command.", "Engineering", "Intermediate"),
    ("Schema designer", "Design a sensible database schema for the requirements below. Include entities, keys, relationships, important constraints, indexes, migration concerns, and example queries.", "Engineering", "Advanced"),
    ("SQL data audit", "Write SQL to audit the supplied dataset for completeness, uniqueness, invalid values, duplicates, referential problems, and anomalous ranges. Explain each check and how to interpret it.", "Data", "Advanced"),
    ("Dashboard spec", "Create a dashboard specification for the audience and decisions below. Define the purpose, prioritized metrics, filters, layout, drill-down behavior, empty states, and refresh expectations.", "Data", "Intermediate"),
    ("Metric definition", "Define the metric below with an exact formula, required fields, inclusion and exclusion rules, grain, edge cases, owners, and an example calculation.", "Data", "Intermediate"),
    ("OKR writer", "Turn the proposed outcome below into clear Objectives and Key Results. Keep objectives aspirational and qualitative, key results measurable, and ensure the set is achievable and non-duplicative.", "Productivity", "Intermediate"),
    ("Retro facilitator", "Create a concise retrospective agenda for the sprint or project below. Include data gathering, trend prompts, actionable themes, owners, due dates, and a closing confidence check.", "Productivity", "Beginner"),
    ("Task prioritizer", "Prioritize the tasks below using an explicit decision framework. Consider impact, urgency, effort, risk, dependencies, and strategic alignment, then recommend what to do, defer, or stop.", "Productivity", "Intermediate"),
    ("Sprint summary", "Summarize the sprint inputs below for a stakeholder update. Highlight outcomes, delivery progress, blocked work, quality signals, decisions, risks, and the next focus.", "Productivity", "Intermediate"),
    ("Interview scorecard", "Create a structured interview scorecard for the role below. Define competencies, evidence prompts, rating anchors, probes, red flags, and an unbiased synthesis format.", "Education", "Intermediate"),
    ("Training module writer", "Create a short training module for the audience below. Include learning objectives, a concept overview, realistic examples, guided practice, a knowledge check, and recap.", "Education", "Intermediate"),
    ("Parent explainer", "Explain the school or learning topic below in age-appropriate language. Give a simple model, practical examples, talking points for a parent or tutor, and a fun practice activity.", "Education", "Beginner"),
    ("Support escalation", "Write an internal support escalation for the customer case below. Summarize impact, evidence, reproduction, customer expectation, work completed, blocked dependencies, and the requested owner action.", "Support", "Intermediate"),
    ("Refund decision explainer", "Explain a refund or replacement decision to a customer in calm, specific language. State what happened, the fair outcome, applicable constraints, next steps, timing, and available follow-up.", "Support", "Intermediate"),
    ("FAQ generator", "Generate a concise FAQ for the product, policy, or feature below. Organize questions from most essential to most nuanced, answer plainly, and flag details that require confirmation.", "Support", "Beginner"),
    ("Case study writer", "Turn the customer story below into a credible case study. Include context, challenge, approach, measurable outcome, quote-ready material, and a clear takeaway without overstating results.", "Content", "Intermediate"),
    ("Video script writer", "Write a concise video script for the topic and audience below. Include a strong hook, spoken sections, visual cues, on-screen text, examples, and a clear final call to action.", "Content", "Intermediate"),
    ("Podcast outline", "Create a natural podcast episode outline from the topic below. Include a cold open, host context, 4–6 discussion segments, guest prompts, a memorable example, and closing question.", "Content", "Intermediate"),
    ("Press release writer", "Draft a factual press release for the announcement below. Include a clear headline, concise summary, supporting details, stakeholder quote placeholders, boilerplate, and media contact fields.", "Content", "Advanced"),
]


def example_for(name):
    examples = {
        "Writing assistant": (
            "Please rewrite this paragraph to be warmer and easier to understand: Our organization has determined that the existing timeline may require adjustment.",
            "We may need to adjust the current timeline. I’ll share the updated dates as soon as we confirm them."
        ),
        "Code reviewer": (
            "Review this Python function:\ndef divide(a, b):\n    return a / b",
            "Finding: division by zero raises an uncaught ZeroDivisionError. Add explicit validation or handle the error at the caller boundary, then add tests for zero and negative values."
        ),
        "Meeting summarizer": (
            "The product and support teams met. We agreed to reduce onboarding steps before Friday. Priya will own the copy; Mina will test the new flow.",
            "Decisions: reduce onboarding steps\nAction: Priya — finalize copy — Friday\nAction: Mina — test the new flow"
        ),
        "Customer response": (
            "A customer waited 12 days for a replacement battery and is asking for a refund.",
            "Thank you for your patience. I’m sorry we didn’t replace the battery within the expected timeframe. I’ll escalate this today and confirm the refund or replacement path within one business day."
        ),
        "Blog outline builder": (
            "Topic: remote meeting fatigue\nAudience: team leads\nGoal: practical improvement ideas",
            "Introduction\n1. Recognize meeting fatigue\n2. Reduce recurring meetings\n3. Improve meeting design\n4. Protect focus time\n5. Build team norms\nConclusion and 30-day plan"
        ),
        "Email reply drafter": (
            "Customer asks whether we can move Friday's onboarding session to next Tuesday.",
            "Subject: Re: Friday onboarding session\n\nHi [Name], Tuesday works for me. I’ll update the invite to [time] and send the prep details before then."
        ),
        "Product requirements": (
            "Idea: let account admins export weekly product usage reports.",
            "Goals: reduce manual reporting\nUsers: account admins\nIn scope: weekly CSV export and email delivery\nOut of scope: custom report builder\nSuccess metric: 40% fewer support requests"
        ),
        "Data analyst": (
            "Revenue rose 8% but renewal revenue fell 3% over the same quarter.",
            "Likely pattern: new sales drove growth while retention weakened. Verify segment mix, cohort retention, and discount effects before concluding the trend."
        ),
        "Social media post": (
            "We just launched reusable prompt templates for customer support teams.",
            "Great customer support starts with a great prompt. Explore reusable support workflows in PromptForge and adapt them to your team."
        ),
        "User story writer": (
            "As an admin, I want to export active team members.",
            "Acceptance: only visible members are exported; inactive users are excluded; CSV headers are documented; permissions are enforced; large exports show progress."
        ),
        "Lesson plan": (
            "Topic: fractions\nLearner: 10-year-old beginners\nLength: 45 minutes",
            "Goal: compare simple fractions\nWarm-up: visualize pizza slices\nMini-lesson: numerator and denominator\nPractice: fraction cards\nCheck: three exit questions"
        ),
        "Negotiation prep": (
            "Renewing a software contract at 20% above the previous price.",
            "Priority: preserve budget\nTradeoff: annual commitment for lower unit cost\nFallback: extend for six months at existing terms\nOpening: explain usage and ask for a revised proposal"
        ),
    }
    return examples.get(name, (
        "Provide the relevant task details, audience, constraints, and source material.",
        "A structured, accurate, and actionable response tailored to those inputs."
    ))


def ensure_seed_data():
    existing_names = set(Prompt.objects.values_list("name", flat=True))
    if not existing_names:
        Prompt.objects.create(prompt_id="prompt-1", name="Support triage", text="Classify the customer message by urgency and return a concise next action.", version=1, active=False, category="Support", difficulty="Beginner")
        Prompt.objects.create(prompt_id="prompt-2", name="Support triage", text="You are a support triage specialist. Classify urgency as low, medium, or high. Explain the decision in one sentence and provide a concrete next action.", version=2, active=True, category="Support", difficulty="Intermediate")
    for name, text, category, difficulty in TEMPLATES:
        if name not in existing_names:
            example_input, example_output = example_for(name)
            Prompt.objects.create(prompt_id=f"prompt-template-{uuid.uuid4()}", name=name, text=text, version=1, category=category, difficulty=difficulty, example_input=example_input, example_output=example_output)
    for prompt in Prompt.objects.filter(example_input="", example_output=""):
        example_input, example_output = example_for(prompt.name)
        prompt.example_input = example_input
        prompt.example_output = example_output
        prompt.save(update_fields=["example_input", "example_output"])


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
        "exampleInput": prompt.example_input,
        "exampleOutput": prompt.example_output,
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


@ensure_csrf_cookie
def home(request):
    ensure_seed_data()
    return render(request, "index.html")


@require_http_methods(["GET"])
def health(request):
    return JsonResponse({"status": "ok", "service": "promptforge"})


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


@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    return JsonResponse({"ok": True})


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
            metadata={"plan": plan},
            subscription_data={"metadata": {"plan": plan}},
            success_url=f"{request.build_absolute_uri('/')}?billing=success",
            cancel_url=f"{request.build_absolute_uri('/')}?billing=canceled",
        )
        return JsonResponse({"configured": True, "checkoutUrl": session.url})
    except Exception:
        return JsonResponse({"configured": True, "error": "Unable to start checkout. Please try again or contact support."}, status=502)


@csrf_exempt
@require_http_methods(["POST"])
def stripe_webhook(request):
    webhook_secret = os.environ.get("STRIPE_WEBHOOK_SECRET")
    if not webhook_secret:
        return HttpResponse("Webhook is not configured.", status=503)
    signature = request.headers.get("Stripe-Signature", "")
    try:
        import stripe
        event = stripe.Webhook.construct_event(request.body, signature, webhook_secret)
    except Exception:
        return HttpResponse("Invalid webhook.", status=400)

    event_type = event["type"]
    event_object = event["data"]["object"]

    if event_type == "checkout.session.completed":
        customer_id = event_object.get("customer")
        subscription_id = event_object.get("subscription")
        plan = (event_object.get("metadata") or {}).get("plan", "pro")
        subscription = Subscription.objects.filter(stripe_customer_id=customer_id).first()
        if subscription:
            subscription.plan = plan if plan in {"pro", "team"} else "pro"
            subscription.status = "active"
            subscription.stripe_subscription_id = subscription_id or subscription.stripe_subscription_id
            subscription.save(update_fields=["plan", "status", "stripe_subscription_id"])

    if event_type in {"customer.subscription.updated", "customer.subscription.deleted"}:
        subscription_id = event_object.get("id")
        customer_id = event_object.get("customer")
        subscription = (
            Subscription.objects.filter(stripe_subscription_id=subscription_id).first()
            or Subscription.objects.filter(stripe_customer_id=customer_id).first()
        )
        if subscription:
            status = event_object.get("status")
            subscription.status = {
                "active": "active",
                "trialing": "active",
                "past_due": "past_due",
                "canceled": "canceled",
                "incomplete": "inactive",
                "incomplete_expired": "inactive",
                "unpaid": "past_due",
            }.get(status, "inactive")
            if event_object.get("metadata", {}).get("plan") in {"pro", "team"}:
                subscription.plan = event_object["metadata"]["plan"]
            subscription.save(update_fields=["plan", "status"])

    return HttpResponse("OK")
