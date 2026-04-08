"""Shared test fixtures for the DataAnalyticsSandbox backend test suite."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime, timezone

from httpx import ASGITransport, AsyncClient


@pytest.fixture
def mock_db():
    """Create a mock async database session."""
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.delete = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    session.flush = AsyncMock()
    session.execute = AsyncMock()
    return session


@pytest.fixture
def sample_project_data():
    return {
        "id": uuid4(),
        "name": "Test Project",
        "description": "A test project",
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }


@pytest.fixture
def sample_session_data(sample_project_data):
    return {
        "id": uuid4(),
        "project_id": sample_project_data["id"],
        "name": "Test Session",
        "description": "A test session",
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }


@pytest.fixture
def app_with_mock_db(mock_db):
    """Create a FastAPI app with the DB dependency overridden."""
    from app.main import app
    from app.db.database import get_db

    async def override_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = override_get_db
    yield app
    app.dependency_overrides.clear()


@pytest.fixture
async def async_client(app_with_mock_db):
    """Async HTTP client for testing API endpoints."""
    transport = ASGITransport(app=app_with_mock_db)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
