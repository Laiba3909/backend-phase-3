# Backend Development Guide

## Project Structure
- `main.py`: FastAPI application entry point
- `models.py`: SQLModel database models
- `db.py`: Database connection and session management
- `auth.py`: JWT authentication utilities
- `routes/`: API route handlers
- `agents/`: AI agent implementations
- `mcp/`: Model Context Protocol tools

## Development Setup
1. Install Python 3.11+
2. Create virtual environment: `python -m venv venv`
3. Activate: `source venv/bin/activate` (Unix) or `venv\Scripts\activate` (Windows)
4. Install dependencies: `pip install -r requirements.txt`
5. Set environment variables (see `.env.example`)
6. Run: `uvicorn main:app --reload --host 0.0.0.0 --port 8000`

## Database Migrations
1. Initialize: `alembic init alembic`
2. Create migration: `alembic revision --autogenerate -m "description"`
3. Apply: `alembic upgrade head`
4. Rollback: `alembic downgrade -1`

## Testing
- Run tests: `pytest`
- Coverage: `pytest --cov=. --cov-report=html`
- API testing: Use Postman or curl
- Load testing: Locust or k6

## API Documentation
- Swagger UI: `/docs`
- ReDoc: `/redoc`
- OpenAPI spec: `/openapi.json`

## Environment Variables


## Code Style
- Follow PEP 8
- Type hints for all functions
- Google-style docstrings
- Black for formatting
- isort for imports
- flake8 for linting