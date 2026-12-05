# Developing AI Arcade

## Prerequisites

Python 3.11–3.13 (3.12 recommended), Node.js 22 LTS, Docker, Git and a code editor. The developer build uses PostgreSQL and Redis in Docker. The four Python services have separate environments: `gateway/.venv`, `mystery/.venv`, `kitchen/.venv`, and `quiz/.venv`.

## Setup, start, stop

```bash
./scripts/setup.sh
./scripts/start-dev.sh
# stop
./scripts/stop-dev.sh
```

`setup.sh` creates `.env` from `.env.example`, generates local secrets and installs each service's own dependencies. Keep the generated `.env` private. `docker compose up --build` starts the frontend, gateway, three games, PostgreSQL, Redis and Mailpit.

## Run tests

```bash
./scripts/run-tests.sh
```

Run a real cost experiment only when the stack is running, a valid real provider key and prices are configured, and the same provider/model is set for all services:

```bash
gateway/.venv/bin/python report.py --runs 20
```

## Folder map

- `shared/`: environment settings, provider switch, practice model, call recorder, request context, secret-safe logs and internal auth helper.
- `gateway/`: account validation, Argon2, JWT/refresh rotation, Redis limits, encrypted BYOK storage, service allowlist, results and leaderboards.
- `mystery/`: public case, separate solution file, case-file search, LangGraph nodes, SQLite checkpoint and saved case state.
- `kitchen/`: CrewAI roles, ingredient validation, async cooking job, recipe/critic validation and allergy enforcement.
- `quiz/`: Google ADK `ParallelAgent` panel, question/answer separation, server timer and scoring.
- `frontend/`: one Nuxt 4 app with login, picker, game pages, BYOK settings and per-game leaderboard pages.

## Adding a game

1. Create a new service directory and a dedicated `requirements-<game>.txt` file.
2. Expose a FastAPI app with `/health` and require `shared.security.from_gateway` on every gameplay route.
3. Add the service URL and exact allowed paths to `gateway/proxy.py`.
4. Add authenticated gateway routes. Never accept scores from the browser; record finished results in the gateway after a trusted game-service response.
5. Add a Nuxt page and a server route under `frontend/server/api`; the browser must not call game services directly.
6. Add 20 or more eval cases, attack cases, unit tests and a row in `HARNESS.md`.
7. Add the game to `docker-compose.yml`, `arcade.json`, `README.md` and `ARCHITECTURE.md`.
8. Run the tests in each service environment and the fake eval harness before opening a pull request.

## Collaboration rules

Fork the repository or be added as a collaborator. Create a feature branch; do not push directly to `main`. Run tests and evals before each pull request. Do not commit `.env`, virtual environments, node modules, local databases, logs, API keys or test account credentials. Review `git diff` and repository history for accidental secrets before pushing.

## Google ADK developer page

From the repository root, export `GOOGLE_API_KEY`, then run:

```bash
cd quiz
.venv/bin/adk web .
```

This opens the ADK developer page for the quiz `root_agent`.

## Framework execution notes

- LangGraph is the primary mystery workflow. Its SQLite checkpointer and game-state SQLite file are stored under `mystery/runtime/` and are excluded from Git.
- CrewAI roles are defined in `kitchen/crew.py`. Set `CREWAI_EXECUTION=true` to exercise the native CrewAI task pipeline. The default provider adapter keeps the fake model usable without a cloud key.
- The Google ADK `ParallelAgent` panel is defined in `quiz/adk_agents.py`. Set `GOOGLE_API_KEY` and `ADK_EXECUTION=true` to execute the native Gemini-based panel. The OpenAI-compatible BYOK adapter remains available for the shared game-model calls.

## Docker networking

The game containers are on a private bridge network. Host-side ports 8301–8303 are bound only to `127.0.0.1` so the local report runner can read each service recorder; they are not reachable from the LAN. Every gameplay route requires `x-internal-secret` plus `x-player-id`.
