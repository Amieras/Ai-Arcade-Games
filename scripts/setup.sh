#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PYTHON_BIN="${PYTHON_BIN:-}"
if [ -z "$PYTHON_BIN" ]; then
  if command -v python3.12 >/dev/null 2>&1; then PYTHON_BIN=python3.12
  elif command -v python3.11 >/dev/null 2>&1; then PYTHON_BIN=python3.11
  else PYTHON_BIN=python3
  fi
fi
"$PYTHON_BIN" - <<'PYVER'
import sys
if sys.version_info < (3,11) or sys.version_info >= (3,14):
    raise SystemExit('Use Python 3.11, 3.12 or 3.13 for the service environments; set PYTHON_BIN if needed.')
print('Using Python',sys.version.split()[0])
PYVER
if [ ! -f .env ]; then cp .env.example .env; fi
"$PYTHON_BIN" - <<'PY'
from pathlib import Path
import secrets,base64,re
p=Path('.env'); text=p.read_text()
defaults={
'DATABASE_URL':'postgresql+psycopg://arcade:arcade_dev_only@postgres:5432/arcade',
'REDIS_URL':'redis://redis:6379/0','LLM_PROVIDER':'fake','LLM_MODEL':'gpt-4.1-mini',
'LLM_BASE_URL':'https://api.openai.com/v1','GATEWAY_URL':'http://127.0.0.1:8000',
'MYSTERY_URL':'http://127.0.0.1:8301','KITCHEN_URL':'http://127.0.0.1:8302','QUIZ_URL':'http://127.0.0.1:8303',
'MAIL_MODE':'mailpit','MAILPIT_HOST':'mailpit','MAILPIT_PORT':'1025','MAIL_FROM':'AI Arcade <no-reply@arcade.local>',
'SITE_URL':'http://localhost:3100','COOKIE_SECURE':'false','ACCESS_MINUTES':'15','REFRESH_DAYS':'7',
'DAILY_MODEL_TOKEN_BUDGET':'50000','PRICE_INPUT_PER_M':'0','PRICE_OUTPUT_PER_M':'0','SPENDING_LIMIT_USD':'5',
'ADK_EXECUTION':'false','CREWAI_EXECUTION':'false','SERVICE_NAME':'arcade','TRACE_ENABLED':'false',
'TRACE_DIR':'logs/traces','TRACE_RETENTION_DAYS':'7'}
secrets_map={'JWT_SECRET':secrets.token_urlsafe(48),'INTERNAL_SECRET':secrets.token_urlsafe(48),'ARCADE_ENCRYPTION_KEY':base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()}
for key,value in {**defaults,**secrets_map}.items():
    match=re.search(rf'^{key}=(.*)$',text,re.M)
    current=match.group(1).strip() if match else ''
    if not current or current in {'replace-with-at-least-32-random-bytes','replace-with-a-different-32-byte-random-secret','generate-fernet-key'}:
        if match: text=text[:match.start(1)]+value+text[match.end(1):]
        else: text+='\n'+key+'='+value+'\n'
p.write_text(text)
PY
for service in gateway mystery kitchen quiz; do
  case "$service" in gateway) req=requirements-gateway.txt;; mystery) req=requirements-mystery.txt;; kitchen) req=requirements-kitchen.txt;; quiz) req=requirements-quiz.txt;; esac
  "$PYTHON_BIN" -m venv "$service/.venv"
  "$service/.venv/bin/pip" install -r "$req"
done
(cd frontend && npm install)
echo "Setup complete. Review .env, then run ./scripts/start-dev.sh"
