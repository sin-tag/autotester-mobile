.PHONY: dev backend frontend db setup lint test docker-up docker-down

# Start everything for development
dev: db backend frontend

# Start MongoDB
db:
	docker compose up -d mongodb

# Start backend (FastAPI)
backend:
	cd backend && uvicorn app.main:app --reload --port 8026

# Start frontend (Next.js)
frontend:
	cd frontend && NEXT_PUBLIC_API_URL=http://localhost:8026/api/v1 NEXT_PUBLIC_WS_URL=ws://localhost:8026/api/v1 npm run dev -- -p 3018

# Initial setup
setup: db
	cd backend && uv pip install -e ".[dev]"
	cd frontend && npm install

# Lint backend
lint:
	cd backend && ruff check app/
	cd backend && ruff format app/

# Run backend tests
test:
	cd backend && pytest -v

# Docker: build and start all services
docker-up:
	docker compose up --build -d

# Docker: stop all services
docker-down:
	docker compose down

# Stop all services
stop:
	docker compose down
