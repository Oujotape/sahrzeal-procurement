.PHONY: up down seed test test-backend test-frontend lint

up:
	docker compose up --build

down:
	docker compose down

# Cria empresas e usuários FICTÍCIOS de demonstração (com a stack no ar)
seed:
	docker compose exec api python -m seeds.seed_demo

# Um único comando para rodar todos os testes
test: test-backend test-frontend

test-backend:
	cd backend && pip install -e ".[dev]" && ruff check . && pytest -q

test-frontend:
	cd frontend && npm install && npm run typecheck && npm run build

lint:
	cd backend && ruff check .
