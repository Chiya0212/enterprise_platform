#!/usr/bin/env bash
# One-command local bootstrap.
set -euo pipefail
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export SECRET_KEY=dev-secret DEBUG=True
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 0.0.0.0:8000
