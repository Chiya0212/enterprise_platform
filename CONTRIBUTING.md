# Contributing

1. Fork and branch from `develop`: `feat/<short-description>`.
2. Install dev deps: `pip install -r requirements-dev.txt` and `pre-commit install`.
3. Keep business logic in `src/<module>/services.py`; views stay thin and class-based.
4. Add tests for every change — the coverage gate is 85% and CI enforces it.
5. Run before pushing: `ruff check . && black . && pytest`.
6. Commit using Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`).
7. Open a PR describing motivation, approach, testing and rollback plan. Two approvals to merge.

Database changes must ship a migration (`python manage.py makemigrations`) and be
backwards compatible for one release so rolling deploys never break.
