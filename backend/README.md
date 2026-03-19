# AIDO Backend API

Backend API for AIDO Experiment Sandbox - A language-based data science platform.

## Setup

### Prerequisites

- Python 3.11+
- Poetry or venv for dependency management
- PostgreSQL 14+ (for database)

### Installation

**Option A: Using venv (recommended)**

1. Create and activate virtual environment:

```bash
# Create venv
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Activate (Unix/macOS)
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

**Option B: Using Poetry**

1. Install dependencies:

```bash
poetry install
```

If `poetry lock` fails, try:

```bash
del poetry.lock  # Windows
# or: rm poetry.lock  # Unix/macOS
poetry lock --no-update
poetry install
```

2. Configure environment variables:

Copy `.env.example` to `.env` and update the values:

```bash
cp .env.example .env
```

Required environment variables:
- `DATABASE_URL` - PostgreSQL connection string
- `OPENAI_API_KEY` - OpenAI API key for LLM integration
- `E2B_API_KEY` - E2B sandbox API key for code execution
- `VERCEL_BLOB_TOKEN` - Vercel Blob storage token for file storage

3. Set up the database:

See [DATABASE_SETUP.md](DATABASE_SETUP.md) for detailed instructions or [QUICK_START.md](QUICK_START.md) for troubleshooting.

Quick start:

```bash
# Option 1: Using helper script (easiest)
python scripts/create_database.py

# Option 2: Manual creation
# Using psql:
psql -U postgres -c "CREATE DATABASE aido_db;"

# Or using pgAdmin GUI
```

4. Run database migrations:

```bash
alembic upgrade head
```

5. Run the development server:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API Documentation

Once the server is running, visit:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application entry point
│   ├── config.py        # Configuration settings
│   ├── api/             # API routes
│   │   ├── __init__.py
│   │   └── health.py    # Health check endpoint
│   ├── models/          # SQLAlchemy database models
│   │   ├── project.py
│   │   ├── session.py
│   │   ├── message.py
│   │   ├── uploaded_file.py
│   │   ├── code_execution.py
│   │   ├── artifact.py
│   │   ├── version.py
│   │   └── shared_experiment.py
│   ├── db/              # Database configuration
│   │   ├── database.py  # SQLAlchemy engine and session
│   │   └── base.py      # Base model class
│   ├── schemas/         # Pydantic schemas (to be implemented)
│   ├── services/        # Business logic services (to be implemented)
│   └── utils/           # Utility functions (to be implemented)
├── migrations/          # Alembic database migrations
│   └── versions/
├── scripts/             # Utility scripts
│   └── init_db.py       # Database initialization
├── tests/               # Test files
├── pyproject.toml       # Poetry dependencies
├── alembic.ini          # Alembic configuration
├── .env.example         # Example environment variables
├── DATABASE_SETUP.md    # Database setup guide
└── README.md
```

## Development

### Database Utilities

Initialize database with tables:

```bash
poetry run python scripts/init_db.py create
```

Drop all tables:

```bash
poetry run python scripts/init_db.py drop
```

Reset database (drop and recreate):

```bash
poetry run python scripts/init_db.py reset
```

Create sample data:

```bash
poetry run python scripts/init_db.py sample
```

### Database Migrations

Create a new migration after model changes:

```bash
poetry run alembic revision --autogenerate -m "Description of changes"
```

Apply migrations:

```bash
poetry run alembic upgrade head
```

Rollback last migration:

```bash
poetry run alembic downgrade -1
```

### Run tests

```bash
poetry run pytest
```

### Format code

```bash
poetry run black .
```

### Lint code

```bash
poetry run ruff check .
```

## Tech Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL + SQLAlchemy ORM
- **Migrations**: Alembic
- **LLM Provider**: OpenAI (GPT-4/GPT-3.5)
- **Code Execution**: E2B Sandbox
- **File Storage**: Vercel Blob
- **Real-time**: WebSockets
