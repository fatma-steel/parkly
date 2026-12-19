.PHONY: up down logs migrate seed seed-postgres seed-mongo test lint auth parking charging billing notification reporting media gateway
up:
	docker compose up --build
down:
	docker compose down
logs:
	docker compose logs -f
migrate:
	docker compose run --rm auth-service sh -c "cd /app/services/auth_service && alembic upgrade head"
	docker compose run --rm parking-service sh -c "cd /app/services/parking_service && alembic upgrade head"
	docker compose run --rm charging-service sh -c "cd /app/services/charging_service && alembic upgrade head"
	docker compose run --rm billing-service sh -c "cd /app/services/billing_service && alembic upgrade head"
	docker compose run --rm reporting-service sh -c "cd /app/services/reporting_service && alembic upgrade head"
seed:
	docker compose run --rm seed
seed-postgres:
	python infra/seed/seed_postgres.py
seed-mongo:
	python infra/seed/seed_mongo.py
test:
	pytest
lint:
	ruff check .
auth:
	python run_service.py auth --reload
parking:
	python run_service.py parking --reload
charging:
	python run_service.py charging --reload
billing:
	python run_service.py billing --reload
notification:
	python run_service.py notification --reload
reporting:
	python run_service.py reporting --reload
media:
	python run_service.py media --reload
gateway:
	python run_service.py gateway --reload
