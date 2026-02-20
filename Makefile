.PHONY: dev backend frontend db setup lint test

# Start everything for development
dev: db backend frontend

# Start MongoDB
db:
	docker compose up -d mongodb

# Start backend (FastAPI)
backend:
	cd backend && uvicorn app.main:app --reload --port 8000

# Start frontend (Next.js)
frontend:
	cd frontend && npm run dev

# Initial setup
setup: db
	cd backend && pip install -e ".[dev]"
	cd frontend && npm install

# Lint backend
lint:
	cd backend && ruff check app/
	cd backend && ruff format app/

# Run backend tests
test:
	cd backend && pytest -v

# Stop all services
stop:
	docker compose down
