# PromptForge

Prompter v2.3 is a local-first prompt evaluation workspace. It provides a searchable prompt library, prompt version management, simulated multi-model benchmarks, persistent evaluation history, interactive charts, and one-click handoff to popular AI chat services.

## Getting started

```bash
python3 -m pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py runserver 0.0.0.0:4173
```

Open http://localhost:4173.

## Core workflows

- **Create or reuse prompts:** Browse built-in templates, search by name or instruction, activate a saved version, or create a new version.
- **Run a benchmark:** Select supported model profiles, set the test-case count, and run a local benchmark simulation.
- **Review results:** Compare scores and latency in charts or inspect the persistent evaluation archive.
- **Continue in an AI chat:** Open the current prompt in ChatGPT, Claude, Gemini, Microsoft Copilot, or Perplexity.
- **Organize prompts:** Filter by category and difficulty and see which prompts fit a task.
- **Share a rating:** Create a local account and save a 1–5 star rating for prompts.
- **Keep an account:** Registration and sign-in use Django's persistent local user and session system.

## Persistence

Prompts, evaluation history, and benchmark results are stored in the SQLite database at `data/prompter.sqlite3`. Django creates the database schema with `manage.py migrate`.

Set `PROMPTER_DB_NAME` to use a custom persistent database location:

```bash
PROMPTER_DB_NAME=/absolute/path/prompter.sqlite3 python3 manage.py runserver 0.0.0.0:4173
```

## Tests

```bash
python3 manage.py test
```

The test suite verifies state loading, benchmark validation, prompt creation, and malformed JSON handling.
