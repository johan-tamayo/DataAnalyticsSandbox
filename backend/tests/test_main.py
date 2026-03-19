"""Tests for the FastAPI app entry point (startup/shutdown events, CORS, etc.)."""

import pytest
from unittest.mock import patch, MagicMock
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_startup_event():
    from app.main import app

    for handler in app.router.on_startup:
        await handler()


@pytest.mark.asyncio
async def test_shutdown_event():
    mock_engine = MagicMock()
    with patch.dict("sys.modules", {}):
        with patch("app.db.engine", mock_engine):
            from app.main import shutdown_event

            await shutdown_event()
    mock_engine.dispose.assert_called_once()


@pytest.mark.asyncio
async def test_cors_headers():
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.options(
            "/api/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
    assert resp.status_code == 200
    assert "access-control-allow-origin" in resp.headers
