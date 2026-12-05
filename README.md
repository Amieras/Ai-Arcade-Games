# AI Arcade

A local-first, three-game AI arcade built around the supplied **Student Brief** and **Backend Logic Handout**. The developer build uses Nuxt 4, a FastAPI gateway, PostgreSQL, Redis, and three independent Python game services.

> **Current delivery status:** this repository contains the source project, local Docker developer environment, tests, evaluation cases, report generator and hand-in documentation. It is not yet a signed Windows/Linux Player installer. The cost report is intentionally generated only by running the measured experiment; no invented token counts, prices or benchmark results are included. The HTTP/HTTPS packet-capture screenshots must be captured on the machine used for the final demonstration.

## Player quick start (developer machine)

1. Install Python 3.11–3.13 (3.12 recommended), Node.js 22 LTS and Docker Desktop / Docker Engine.
2. In the repository root run:

   ```bash
   ./scripts/setup.sh
   ```

   This creates `.env`, generates local signing/encryption secrets, creates one Python virtual environment per service, and installs the frontend packages. Review `.env` before continuing.
3. Start the complete local stack:

   ```bash
   ./scripts/start-dev.sh
   ```

4. Open [http://localhost:3100](http://localhost:3100). Create an account and sign in.
5. Open **Settings / BYOK** to save your own OpenAI-compatible API key. The key is sent to the local gateway, encrypted with Fernet before it is stored, and never returned to the page. You can remove it at any time. The app can also use the practice model with `LLM_PROVIDER=fake` and no key.
6. Play Midnight Mansion, Fridge Wars and Quiz Showdown. Each game has a separate leaderboard link.
7. Mailpit's local inbox is at [http://localhost:8025](http://localhost:8025). Password-reset links are sent there in developer mode.
8. Stop the stack with `./scripts/stop-dev.sh`.

The BYOK key is accepted by the browser form and posted to the local server; it is not stored in browser local storage, returned in API responses, or shipped in the source or installer. Use HTTPS for any non-local deployment.

## Games and framework choices

| Game | Framework | Why this pairing fits |
|---|---|---|
| Midnight Mansion | LangChain + LangGraph | A detective case is stateful: a router selects an action node, shared state tracks evidence and questions, a checkpointer saves the thread, and `interrupt` pauses before judging an accusation. |
| Fridge Wars | CrewAI | A cooking team has distinct roles (pantry inspector, chef, nutritionist and critic) and a sequential review flow. The critic receives only the finished recipe. Python owns allergy checks, score thresholds and retry caps. |
| Quiz Showdown | Google ADK | A quiz panel naturally fans out to a fact checker, host and three contestants in a `ParallelAgent` workflow. Python owns the answer key, timer, round count and scoring. |

The model writes words; Python decides outcomes.

## Separate leaderboards

- **Midnight Mansion:** most solved cases, then fewest total questions used.
- **Fridge Wars:** highest total critic score from served dishes, then fewest redos.
- **Quiz Showdown:** highest total points, then most finished games.

Each board shows the top 10 by username and public Game ID only. The signed-in player also sees their own rank when outside the top 10. The gateway records each finished game once; the browser cannot submit a score.

## Configuration and BYOK

- `.env.example` lists setting names only. Never commit `.env`.
- `LLM_PROVIDER=fake` selects the deterministic practice model when no player key is configured. A saved BYOK key intentionally overrides the fake provider for that player.
- A player can save an OpenAI-compatible key through Settings. The gateway encrypts it at rest using `ARCADE_ENCRYPTION_KEY`, passes it only over the private service network, and does not expose it in responses or logs.
- `LLM_BASE_URL` is the default OpenAI-compatible endpoint. The per-player model field is stored with the encrypted key.
- Set `TRACE_ENABLED=true` to save full prompts/replies to developer-only JSONL traces under `logs/traces/`; this is off by default and prunes files older than `TRACE_RETENTION_DAYS`.
- `CREWAI_EXECUTION=true` enables the native CrewAI role pipeline when a player BYOK key or global `LLM_API_KEY` is available. `GOOGLE_API_KEY` plus `ADK_EXECUTION=true` enables the native Google ADK parallel panel. The default BYOK model adapter is OpenAI-compatible; a Gemini key is required for native ADK LLM execution.
- Generate a Fernet key with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` if you need to rotate the local encryption key. Rotating it without re-encrypting saved keys makes existing saved keys unreadable.

## Tests and evaluation

```bash
./scripts/run-tests.sh
```

The evaluation set contains at least 20 cases per game, across normal, edge and attack categories. The fake evaluation is a deterministic plumbing/code-grader baseline. Use `gateway/.venv/bin/python evals/run.py --model real` from the gateway environment only after configuring a real provider. It runs model-backed cases plus code graders; manual review of style/character-quality outputs remains a student validation step.

## Cost and latency experiment

Start the Docker stack before running the report. The brief requires one warm-up and 20 measured games per game (60 measured games total). The script asks for confirmation and stops when its configured spending limit is exceeded. Keep `CREWAI_EXECUTION=false` and `ADK_EXECUTION=false` for the per-model-call baseline report; native framework usage is aggregated differently.

```bash
gateway/.venv/bin/python report.py --runs 20
```

Use `gateway/.venv/bin/python report.py --runs 20 --yes` for a deliberate non-interactive run. Configure `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `PRICE_INPUT_PER_M`, `PRICE_OUTPUT_PER_M` and `SPENDING_LIMIT_USD` in `.env`. The script writes:

- `reports/cost_report_<date>.csv` — one row per recorded model call
- `reports/summary.json` — the machine-readable metrics
- `reports/cost_report_<date>.md` — the readable report

The generated `reports/` folder is ignored by Git; force-add the verified required report files when preparing the submission branch. Never submit fake-model metrics as real-provider measurements.

## Security and local services

- Gateway account passwords use Argon2 hashes. JWT access and rotating refresh tokens use HttpOnly cookies; local HTTP sets `COOKIE_SECURE=false`. Set it to `true` behind HTTPS.
- Redis holds shared developer-build rate limits. The player-only build should use SQLite and single-process in-memory limits (not part of this developer compose stack).
- Game services are published only on host loopback (`127.0.0.1:8301–8303`), never on a LAN interface, and require the gateway internal secret. Inside Docker they communicate over a private bridge network.
- The compose stack uses PostgreSQL, Redis, Mailpit and the three game services. The web app is on port 3100.
- Caddy configuration is provided for the local HTTPS transport demonstration. See `SECURITY.md`.

## Troubleshooting

- **Gateway cannot connect to a game:** check `docker compose ps` and `docker compose logs mystery kitchen quiz gateway`.
- **BYOK key test fails:** verify the key, model name, endpoint and provider compatibility. Check that `LLM_BASE_URL` is correct for your endpoint.
- **No password-reset email:** check Mailpit at port 8025 and `MAILPIT_HOST` / `MAILPIT_PORT`.
- **Key encryption error:** make sure `ARCADE_ENCRYPTION_KEY` is a valid Fernet key and was generated before saving a key.
- **Port in use:** change the host-side published port in `docker-compose.yml`, not the internal service ports without also updating `gateway/proxy.py`.
- **A service dependency fails to install:** activate that service's own environment and install its matching `requirements-*.txt` file. Do not merge framework dependencies into one service environment.

## Folder map

```text
shared/       shared settings (`arcade.py`), practice model, provider switch, recorder, security context, structured logs and opt-in traces
gateway/     accounts, JWT, limits, BYOK encryption, gateway proxy and results
mystery/      LangGraph detective game, case data, private solution and checkpoint state
kitchen/      CrewAI roles and Fridge Wars job/rules engine
quiz/         Google ADK panel and Quiz Showdown scoring engine
frontend/     Nuxt 4 app, pages, composables/server API routes
evals/        20+ cases per game, graders and evaluation runner
reports/      generated cost/latency outputs (not committed by default)
tests/        unit and security-boundary tests
scripts/      setup, start, stop and test scripts
```

## Submission checklist

- [ ] Run the full developer build from a clean clone.
- [ ] Run `./scripts/run-tests.sh` in the four separate service environments and preserve the output.
- [ ] Complete 20 real measured runs per game and commit the verified report.
- [ ] Capture HTTP and HTTPS sign-in traffic on the demo machine and attach screenshots in `SECURITY.md`.
- [ ] Run `pip-audit` and `npm audit`; document the dated results.
- [ ] Build and test the standalone Windows and Linux Player installers on their respective systems, then publish them as GitHub Releases.
- [ ] Verify the repository history contains no secrets before pushing.
