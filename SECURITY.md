# Security controls and transport evidence

## Implemented controls

- Argon2 password hashes with per-password salts; no plaintext password or password hash is returned from API routes.
- Case-insensitive unique email and username indexes in the database.
- Generic sign-in error and generic forgot-password response.
- Single-use reset token hashes with a 30-minute expiry; reset increments the user's token version and deletes refresh sessions.
- HS256 access JWT, 15-minute expiry, HttpOnly cookie, SameSite attributes and token-version revocation. Refresh tokens are hashed, rotated and reuse of an old token revokes the player sessions.
- Redis rate limiting in developer Docker mode. Local fallback counters are in-memory and single-process only.
- Per-player model key encrypted with Fernet at rest. The key is not returned, logged or placed in a URL. Internal service requests use a shared secret.
- Game services are published only on host loopback ports 8301–8303 for local benchmarking; they are not exposed to the LAN. The gateway allowlists paths and passes player ID and internal secret.
- Private responses use `Cache-Control: no-store`; API responses do not include the secret solution before game completion.
- Structured log cleaning removes password/token/API-key/secret/cookie/authorization fields and truncates long fields.

## Local HTTPS demo

The included `Caddyfile` redirects HTTP to HTTPS, uses Caddy's local certificate for `arcade.localhost`, and sets HSTS. Install Caddy **2.11.9 or newer**, trust its local CA certificate, then run the stack and Caddy on the host. Set `COOKIE_SECURE=true` in `.env` before starting the gateway for the HTTPS demo. The Docker developer stack publishes Nuxt on `127.0.0.1:3100`; Caddy reverse-proxies that host port.

```bash
# terminal 1
./scripts/start-dev.sh
# terminal 2 (with Caddy 2.11.9+ installed)
caddy run --config Caddyfile
```

Open `https://arcade.localhost`. Verify the certificate is trusted before capturing traffic. The Caddyfile intentionally uses only `reverse_proxy` plus a redirect/header directive; do not add static file serving or broad path rewriting.

## Required transport capture evidence — NOT YET CAPTURED

The assignment requires screenshots from the student's own machine. This repository does not fabricate screenshots or claim that a packet capture has been performed.

1. On macOS, use `lo0`; on Linux, `lo`; on Windows, install Npcap and capture loopback.
2. For the controlled HTTP test, set `COOKIE_SECURE=false`, restart the stack, and submit sign-in directly to `http://localhost:3100/api/auth/login` (bypassing Caddy). Capture the request and show the password is readable in the local HTTP payload.
3. Set `COOKIE_SECURE=true` and `SITE_URL=https://arcade.localhost`, restart the gateway, then repeat through `https://arcade.localhost`. Show that the payload is encrypted and the password is not readable in the capture.
4. Save the two screenshots in `docs/security-evidence/` and add their filenames, capture date, tool and interface below.

| Evidence | Filename | Date / interface | Status |
|---|---|---|---|
| HTTP local sign-in capture | `docs/security-evidence/http-signin.png` | Fill after capture | Pending |
| HTTPS local sign-in capture | `docs/security-evidence/https-signin.png` | Fill after capture | Pending |
| Response secret-scan test | `tests/test_mystery.py`, `tests/test_quiz.py`, `tests/test_kitchen.py`, `tests/test_accounts.py` | Run each service's test command | Unit payload checks included; full HTTP response scan pending |

## Audit before submission

```bash
pip-audit -r requirements-gateway.txt
pip-audit -r requirements-mystery.txt
pip-audit -r requirements-kitchen.txt
pip-audit -r requirements-quiz.txt
cd frontend && npm audit
```

Record the date, package, advisory, severity, fixed version and mitigation here. Dependency pins are reproducible starting points, not a claim that a current audit is clean.

## Secret-history check

Before pushing, search the working tree and full Git history for keys and credentials. If a real key was committed, revoke it at the provider; deleting it in a later commit is not enough.

```bash
git grep -nE 'sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{20,}' || true
git log -p --all | grep -E 'sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{20,}' || true
```
