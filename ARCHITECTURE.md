# Architecture and request flow

## System diagram

```text
Browser
  | same-origin HTTP-only cookie
  v
Nuxt 4 (picker, login, 3 game screens, Nuxt server routes)
  | forwards only allowlisted paths + cookie
  v
FastAPI Gateway
  |-- Argon2 account store / JWT / refresh rotation
  |-- Redis rate limits and daily token budget
  |-- encrypted per-player BYOK settings
  |-- PostgreSQL users, reset tokens, refresh sessions, results
  |-- private service proxy + result recorder
  |
  +--> Midnight Mansion : FastAPI + LangChain/LangGraph + SQLite checkpoint
  +--> Fridge Wars      : FastAPI + CrewAI role pipeline + background job
  +--> Quiz Showdown    : FastAPI + Google ADK ParallelAgent
  |
  +--> OpenAI-compatible model API (cloud only; key never sent to browser)
```

## One click request path

1. A signed-in browser makes a same-origin request to a Nuxt `/api/...` server route. The browser only knows Nuxt; it does not know the game-service URLs.
2. Nuxt forwards the HttpOnly cookie and an allowlisted path to the gateway. The model key is not in the cookie, URL, browser storage or response.
3. The gateway verifies the JWT signature, expiry and token version, loads the player, applies the Redis action/new-game limit and daily model budget, then looks up that player's encrypted BYOK key.
4. The gateway decrypts the key in memory and sends it only in an internal header to the chosen game service, alongside the player ID, public Game ID, request ID and shared internal secret.
5. The game service verifies the internal secret. Python validates the action before it invokes its framework/model workflow.
6. The model provider returns content and provider token usage. The shared model adapter records latency/tokens and calls the gateway's internal usage endpoint. The gateway checks the daily token ceiling before a model call and records provider-reported token usage after it returns.
7. The game returns only the public game state. The gateway records a result when the trusted game reports completion. The browser cannot post or edit scores.
8. Nuxt returns the safe response to the browser.

## Failure paths

- **Signed out / invalid token:** gateway returns 401; Nuxt route guard sends the player to `/login`.
- **Rate or daily budget limit:** gateway returns 429 with `Retry-After`; the UI should ask the player to wait.
- **Game service unavailable:** gateway returns 503 and the page shows that the game is not running.
- **Model timeout:** service/gateway returns a bounded error; the page can retry. The engine must not mark an incomplete game as won or served.
- **Allergy conflict / invalid answer / invalid accusation:** Python refuses the action; model output cannot override the rule.

## Endpoint map

| Layer | Endpoint | Purpose |
|---|---|---|
| Nuxt | `/login`, `/` | Sign-in and game picker |
| Nuxt | `/games/mystery`, `/games/kitchen`, `/games/quiz` | Three game screens |
| Nuxt server | `/api/auth/register`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/forgot`, `/api/auth/reset` | Auth forwarding and cookie handling |
| Nuxt server | `/api/games/**` | Same-origin game proxy |
| Nuxt server | `/api/leaderboard/:game` | Per-game leaderboard |
| Gateway | `POST /auth/register`, `/auth/login`, `/auth/logout`, `/auth/refresh`, `/auth/forgot`, `/auth/reset` | Account and session lifecycle |
| Gateway | `GET /me`, `/leaderboard/{game}` | Player and leaderboard |
| Gateway | `/games/mystery/**` | Midnight Mansion proxy |
| Gateway | `/games/kitchen/**` | Fridge Wars proxy |
| Gateway | `/games/quiz/**` | Quiz Showdown proxy |
| Gateway | `/settings/byok` | Save/status/remove encrypted player key |
| Gateway internal | `/internal/usage/check`, `/internal/usage`, `/internal/results` | Service-to-gateway usage/result callbacks; internal secret required |
| Mystery service | `/health`, `/case`, `/games`, `/games/{id}`, `/games/{id}/action` | Detective game |
| Kitchen service | `/health`, `POST /games`, `POST /games/{id}/cook`, `GET /games/{id}` | Draft, start and poll a background cooking job |
| Quiz service | `/health`, `/games`, `/games/{id}`, `/games/{id}/round`, `/games/{id}/answer` | Quiz lifecycle |

## Data isolation

- `mystery/data/case.json` is public; `mystery/data/solution.json` is read only inside the graph's judging node after the confirmation interrupt.
- `kitchen` sends the food critic only the finished recipe, not the player's raw ingredient text or instruction string. The allergy decision is plain Python.
- `quiz` stores the correct option on the server and removes it from the public round response. Contestants receive only the question and four options; code scores their picks.
