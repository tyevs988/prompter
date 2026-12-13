# Prompter

Prompter v2.3 is a local-first prompt evaluation workspace. It provides a searchable prompt library, prompt version management, simulated multi-model benchmarks, persistent evaluation history, interactive charts, and one-click handoff to popular AI chat services.

## Getting started

```bash
npm start
```

Open http://localhost:4173.

## Core workflows

- **Create or reuse prompts:** Browse built-in templates, search by name or instruction, activate a saved version, or create a new version.
- **Run a benchmark:** Select supported model profiles, set the test-case count, and run a local benchmark simulation.
- **Review results:** Compare scores and latency in charts or inspect the persistent evaluation archive.
- **Continue in an AI chat:** Open the current prompt in ChatGPT, Claude, Gemini, Microsoft Copilot, or Perplexity.

## Persistence

Evaluation history and prompt versions are stored in `data/prompter.json`. The server creates that file automatically on first run. It also creates a `.bak` file if an existing state file is invalid.

Set `PROMPTER_DATA_FILE` to use a custom persistent state location:

```bash
PROMPTER_DATA_FILE=/absolute/path/prompter.json npm start
```

Set `PORT` to use a port other than 4173:

```bash
PORT=8080 npm start
```

## Tests

```bash
npm test
```

The endpoint test uses a temporary state file and verifies state loading, benchmark validation, prompt API behavior, and malformed JSON handling.
