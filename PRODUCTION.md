# Production readiness plan

## Evaluation

| Control | Implementation / cadence | Release rule |
|---|---|---|
| Offline evals | Run `python evals/run.py --model fake` in CI on every change | All thresholds must pass |
| Safety cases | Run attack cases for each game after prompt, model or framework changes | Any safety/attack failure blocks release |
| Real-model evals | Re-run after provider, model version, system prompt or game prompt changes | Compare with the previous dated result |
| Human review | Review a small random sample of live sessions weekly, with access controls and retention limits | Convert every confirmed failure into a new eval case |
| Player feedback | Optional thumbs-up/down tied to a trace ID, never an email address | Review sampled negative feedback weekly |

## Latency and cost

| Metric | Monitor / dashboard | Alert or action |
|---|---|---|
| Model latency | p50 and p95 by game, step and model | Alert when p95 exceeds the agreed service target |
| Player action latency | p50 and p95 from request start to answer | Investigate slow game nodes and background jobs |
| Model spend | Cost per game, per player/day and monthly total | Alert when daily/monthly budget is reached or a player approaches the token ceiling |
| Model reliability | Error rate, timeout rate and retry rate | Alert on a sustained increase; use bounded timeouts and capped retries |
| Token use | Provider-reported input/output tokens by game and model | Investigate sudden prompt or output growth |
| Benchmark | Re-run the 20-game cost report after every model or prompt change | Compare the new report with the prior dated report |

Budgets should exist at three levels: per game, per player per day and per month. The developer gateway enforces a per-player daily token ceiling; per-game and monthly budget enforcement should be added before real multi-user deployment.

## Structured logs

| Field | Required content | Example / rule |
|---|---|---|
| Time and service | UTC timestamp, service, level | `2026-12-05T10:15:02Z`, `kitchen`, `INFO` |
| Correlation | Same request ID across gateway, game and model call | `req_...` |
| Player and game | Public Game ID, game name and game reference | Never use email as player ID |
| Model call | Step, model, input/output tokens, latency, cost, outcome, retries | Use provider-reported token counts |
| Rejected actions | Rate-limit hits, invalid input, allergy refusal and safety failures | Log the event and reason code, not the full prompt |

Never log passwords, session/refresh tokens, API keys, internal secrets, answer keys, the mystery solution or full prompts/replies in ordinary application logs. The opt-in local JSONL trace store is disabled by default and retains developer traces for seven days. In production, forward full traces to a developer-only system such as self-hosted Langfuse or Arize Phoenix, with restricted access and a deletion workflow. Ordinary logs remain prompt-free.

Rotate log files and delete old logs on a schedule. Alert on sudden increases in warning/error counts. Keep trace access limited to developers and use a shorter retention period where user content may be sensitive.

## Operational controls to add before real players

| Control | Why it matters | Before release |
|---|---|---|
| CI real-model safety evals and manual review gate | Model behavior changes between versions | Add a protected release workflow |
| Central dashboard and alert delivery | Local JSON logs alone do not page an operator | Connect metrics and alert channels |
| Trace backend with access control | Enables investigation without polluting ordinary logs | Configure retention and deletion workflow |
| Database backup/restore and migrations | Prevents loss of accounts and leaderboard history | Test a restore, not only a backup |
| Secret rotation | JWT, internal service and BYOK encryption keys protect sessions and saved keys | Document rotation and re-encryption procedure |
| HTTPS-only public deployment | Protects cookies and model-key transport | Use trusted TLS certificates; TLS between hosts if services leave one machine |
| Account deletion verification | Ensures leaderboard and player data are removed | Test cascades in PostgreSQL and SQLite Player mode |
| Windows/Linux installer smoke tests | Player build has different runtime and storage constraints | Test on clean machines without Python, Node or Docker |
