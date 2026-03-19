# AIDO Backend API

Backend API for AIDO Experiment Sandbox - A language-based data science platform.

## Setup

### Prerequisites

- Python 3.11+
- Poetry for dependency management

### Installation

1. Install dependencies:

```bash
poetry install
```

2. Activate virtual environment:

```bash
poetry shell
```

3. Run the development server:

```bash
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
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
│   └── api/             # API routes
│       ├── __init__.py
│       └── health.py    # Health check endpoint
├── tests/               # Test files
├── pyproject.toml       # Poetry dependencies
└── README.md
```

## Development

### Run tests

### Format code

```bash
poetry run black .
```

### Lint code

```bash
poetry run ruff check .
```
