# Delivery status

| Requirement | Source project status | Evidence / remaining action |
|---|---|---|
| Nuxt 4 app, picker and three game screens | Implemented | `frontend/` |
| FastAPI gateway and account lifecycle | Implemented in source | `gateway/`, `tests/test_accounts.py` |
| Argon2, JWT, rotating refresh, rate limits | Implemented in source | `gateway/security.py`, `gateway/limits.py` |
| BYOK, encrypted at rest, key test | Implemented in source | `gateway/byok.py`, Settings page |
| LangChain + LangGraph detective game | Implemented in source | `mystery/`; full framework tests require installing its service environment |
| CrewAI cooking roles and rules | Implemented in source; native CrewAI execution is opt-in | `kitchen/` |
| Google ADK panel | Implemented in source; native Gemini panel is opt-in | `quiz/`, `quiz/agent.py` |
| PostgreSQL, Redis, Mailpit developer stack | Implemented in Docker Compose | `docker-compose.yml` |
| Per-game leaderboards | Implemented in source | `gateway/results.py` |
| AI harness and structured logs | Implemented in source | `HARNESS.md`, `shared/logs.py` |
| Unit tests | 18 passed in the available local environment; LangGraph-dependent tests require the mystery service environment | `tests/`, CI matrix installs each framework separately |
| 20 eval cases per game | Included; fake run passed 20/20 per game (3 repeats) in this workspace | `evals/cases/`, `evals/results/2026-12-05.json` |
| Real-model evaluation | Script included; not run here | Configure `.env`, run `gateway/.venv/bin/python evals/run.py --model real` |
| 20-game real cost/latency report per game | Script included; not run here | Start stack, configure model prices and run `gateway/.venv/bin/python report.py --runs 20` |
| HTTPS transport screenshots | Not captured | Follow `SECURITY.md` on your machine |
| Windows and Linux Player installers | Not built | See `player_build/README.md` |
| GitHub Releases for Player build | Not published | Requires target-platform packaging and clean-machine testing |
| Current dependency audit | Not run here | Run `pip-audit` and `npm audit`, then record findings in `SECURITY.md` |

A source file existing is not the same as a completed real-provider experiment, transport capture, installer or release. Complete the remaining machine-specific checks before final submission.
