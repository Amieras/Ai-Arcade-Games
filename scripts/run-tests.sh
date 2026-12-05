#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT"
for service in gateway mystery kitchen quiz; do "$service/.venv/bin/pip" install -q -r requirements-test.txt; done
gateway/.venv/bin/pytest -q tests/test_accounts.py tests/test_security_boundaries.py
mystery/.venv/bin/pytest -q tests/test_mystery.py
kitchen/.venv/bin/pytest -q tests/test_kitchen.py
quiz/.venv/bin/pytest -q tests/test_quiz.py
python evals/run.py --model fake
