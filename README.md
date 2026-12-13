# PromptForge

PromptForge is a polished local-first workspace for creating, improving, saving, rating, and sharing AI prompts. It includes guided wizards, beginner tutorials, a searchable prompt library, and one-click handoff to popular AI chat services.

## Getting started

```bash
python3 -m pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py runserver 0.0.0.0:4173
```

Open http://localhost:4173.

## Docker

Build and start the production-style container:

```bash
docker compose up --build
```

Open http://localhost:4173. Prompt data is stored in the `promptforge-data` Docker volume.

Stop the container without deleting data:

```bash
docker compose down
```

Start with custom environment values:

```bash
cp .env.example .env
docker compose --env-file .env up --build
```

The container runs migrations and collects static assets before starting Gunicorn. The health endpoint is available at `http://localhost:4173/health/`.

## Core workflows

- **Create or reuse prompts:** Browse built-in templates, search by name or instruction, activate a saved version, or create a new version.
- **Build a prompt:** Use the Prompt Studio or guided standard, system, and master prompt wizards.
- **Learn:** Follow practical tutorials for role, task, context, format, system rules, and reusable prompt frameworks.
- **Review and organize:** Search, filter, version, activate, and rate prompts.
- **Continue in an AI chat:** Open the current prompt in ChatGPT, Claude, Gemini, Microsoft Copilot, or Perplexity.
- **Choose a plan:** Preview Free, Pro, Team, and Enterprise offerings.
- **Organize prompts:** Filter by category and difficulty and see which prompts fit a task.
- **Share a rating:** Create a local account and save a 1–5 star rating for prompts.
- **Keep an account:** Registration and sign-in use Django's persistent local user and session system.

## Persistence

Prompts, prompt ratings, and subscription state are stored in the SQLite database at `data/prompter.sqlite3`. Django creates the database schema with `manage.py migrate`.

Set `PROMPTER_DB_NAME` to use a custom persistent database location:

```bash
PROMPTER_DB_NAME=/absolute/path/prompter.sqlite3 python3 manage.py runserver 0.0.0.0:4173
```

## Stripe billing setup

Set the following environment variables to enable subscription checkout:

```bash
STRIPE_SECRET_KEY=sk_test_or_live_key
STRIPE_PRO_PRICE_ID=price_pro
STRIPE_TEAM_PRICE_ID=price_team
STRIPE_WEBHOOK_SECRET=whsec_webhook_secret
```

The checkout endpoint requires an account and creates a Stripe customer on first upgrade. Configure matching success, cancellation, and webhook handling before taking production payments.

## Tests

```bash
python3 manage.py test
```

The test suite verifies state loading, prompt creation, account registration, prompt ratings, and malformed JSON handling.
