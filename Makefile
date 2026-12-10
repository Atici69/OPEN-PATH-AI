.PHONY: up down api-test api-lint api-typecheck web-typecheck check

up:
	docker compose up --build

down:
	docker compose down

api-test:
	cd services/api && pytest -q

api-lint:
	cd services/api && ruff check .

api-typecheck:
	cd services/api && mypy app

web-typecheck:
	cd apps/web && npm run typecheck

check: api-lint api-typecheck api-test
