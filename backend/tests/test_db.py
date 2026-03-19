"""Tests for the database module (get_db dependency)."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock


@pytest.mark.asyncio
async def test_get_db_yields_session():
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.close = AsyncMock()

    mock_session_maker = MagicMock()
    mock_session_maker.return_value.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session_maker.return_value.__aexit__ = AsyncMock(return_value=False)

    with patch("app.db.database.AsyncSessionLocal", mock_session_maker):
        from app.db.database import get_db

        gen = get_db()
        session = await gen.__anext__()
        assert session is mock_session
        try:
            await gen.__anext__()
        except StopAsyncIteration:
            pass


@pytest.mark.asyncio
async def test_get_db_rollback_on_exception():
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock(side_effect=Exception("commit failed"))
    mock_session.rollback = AsyncMock()
    mock_session.close = AsyncMock()

    mock_session_maker = MagicMock()
    mock_session_maker.return_value.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session_maker.return_value.__aexit__ = AsyncMock(return_value=False)

    with patch("app.db.database.AsyncSessionLocal", mock_session_maker):
        from app.db.database import get_db

        gen = get_db()
        await gen.__anext__()
        with pytest.raises(Exception, match="commit failed"):
            await gen.__anext__()
