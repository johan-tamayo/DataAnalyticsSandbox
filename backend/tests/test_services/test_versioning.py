"""Tests for the VersioningService."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

from app.services.versioning import VersioningService
from app.models.message import MessageRole


def _mock_version(session_id=None, snapshot_data=None):
    v = MagicMock()
    v.id = uuid4()
    v.session_id = session_id or uuid4()
    v.name = "v1"
    v.description = None
    v.created_at = datetime.now(timezone.utc)
    v.updated_at = datetime.now(timezone.utc)
    v.snapshot_data = snapshot_data or {
        "message_ids": [],
        "file_ids": [],
        "artifact_ids": [],
        "execution_ids": [],
        "messages": [],
        "executions": [],
        "artifacts": [],
    }
    return v


class TestCreateSnapshot:
    @pytest.mark.asyncio
    async def test_session_not_found(self):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(ValueError, match="not found"):
            await VersioningService.create_snapshot(db, uuid4(), "v1")

    @pytest.mark.asyncio
    async def test_success(self):
        db = AsyncMock()
        db.add = MagicMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        session_id = uuid4()

        session = MagicMock()
        session.id = session_id
        msg = MagicMock()
        msg.id = uuid4()
        msg.session_id = session_id
        msg.role = MessageRole.USER
        msg.content = "hi"
        msg.created_at = datetime.now(timezone.utc)
        msg.updated_at = datetime.now(timezone.utc)

        call_count = [0]

        def fake_execute(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = session
            elif call_count[0] == 2:
                r.scalars.return_value.all.return_value = [msg]
            elif call_count[0] == 3:
                r.all.return_value = []
            elif call_count[0] == 4:
                r.scalars.return_value.all.return_value = []
            elif call_count[0] == 5:
                r.scalars.return_value.all.return_value = []
            return r

        db.execute = AsyncMock(side_effect=fake_execute)

        await VersioningService.create_snapshot(db, session_id, "v1", "desc")
        db.add.assert_called_once()
        db.commit.assert_called_once()


class TestGetVersion:
    @pytest.mark.asyncio
    async def test_found(self):
        db = AsyncMock()
        v = _mock_version()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = v
        db.execute = AsyncMock(return_value=mock_result)

        result = await VersioningService.get_version(db, v.id)
        assert result is v

    @pytest.mark.asyncio
    async def test_not_found(self):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        result = await VersioningService.get_version(db, uuid4())
        assert result is None


class TestGetVersionDetail:
    @pytest.mark.asyncio
    async def test_not_found(self):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        result = await VersioningService.get_version_detail(db, uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_found_with_files(self):
        db = AsyncMock()
        file_id = uuid4()
        v = _mock_version(
            snapshot_data={
                "message_ids": [],
                "file_ids": [str(file_id)],
                "artifact_ids": [],
                "execution_ids": [],
                "messages": [],
                "executions": [],
                "artifacts": [],
            }
        )

        uf = MagicMock()
        uf.id = file_id
        uf.filename = "data.csv"
        uf.blob_url = "https://blob/data.csv"
        uf.file_size = 100
        uf.created_at = datetime.now(timezone.utc)

        call_count = [0]

        def fake_execute(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = v
            else:
                r.scalars.return_value.all.return_value = [uf]
            return r

        db.execute = AsyncMock(side_effect=fake_execute)

        result = await VersioningService.get_version_detail(db, v.id)
        assert result is not None
        assert len(result["files"]) == 1

    @pytest.mark.asyncio
    async def test_found_no_files(self):
        db = AsyncMock()
        v = _mock_version()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = v
        db.execute = AsyncMock(return_value=mock_result)

        result = await VersioningService.get_version_detail(db, v.id)
        assert result is not None
        assert result["files"] == []


class TestListVersions:
    @pytest.mark.asyncio
    async def test_empty(self):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        db.execute = AsyncMock(return_value=mock_result)

        result = await VersioningService.list_versions(db, uuid4())
        assert result == []

    @pytest.mark.asyncio
    async def test_with_versions(self):
        db = AsyncMock()
        versions = [_mock_version(), _mock_version()]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = versions
        db.execute = AsyncMock(return_value=mock_result)

        result = await VersioningService.list_versions(db, uuid4())
        assert len(result) == 2


class TestRestoreVersion:
    @pytest.mark.asyncio
    async def test_not_found(self):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(ValueError, match="not found"):
            await VersioningService.restore_version(db, uuid4())

    @pytest.mark.asyncio
    async def test_restore_deletes_extras(self):
        """Test that entities not in snapshot get deleted."""
        db = AsyncMock()
        db.commit = AsyncMock()
        db.flush = AsyncMock()
        db.add = MagicMock()

        session_id = uuid4()
        snap_msg_id = uuid4()
        extra_msg_id = uuid4()
        extra_art_id = uuid4()
        extra_exec_id = uuid4()

        v = _mock_version(
            session_id=session_id,
            snapshot_data={
                "message_ids": [str(snap_msg_id)],
                "file_ids": [],
                "artifact_ids": [],
                "execution_ids": [],
                "messages": [],
                "executions": [],
                "artifacts": [],
            },
        )

        session = MagicMock()
        session.id = session_id

        call_count = [0]

        def fake_execute(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = v
            elif call_count[0] == 2:
                r.all.return_value = [(snap_msg_id,), (extra_msg_id,)]
            elif call_count[0] == 3:
                r.all.return_value = [(extra_art_id,)]
            elif call_count[0] == 4:
                r.all.return_value = [(extra_exec_id,)]
            elif call_count[0] <= 7:
                pass
            else:
                r.scalar_one.return_value = session
            return r

        db.execute = AsyncMock(side_effect=fake_execute)

        result = await VersioningService.restore_version(db, v.id)
        assert result is session

    @pytest.mark.asyncio
    async def test_restore_recreates_missing_entities(self):
        """Test that entities in snapshot but missing from DB get recreated."""
        db = AsyncMock()
        db.commit = AsyncMock()
        db.flush = AsyncMock()
        db.add = MagicMock()

        session_id = uuid4()
        msg_id = uuid4()
        exec_id = uuid4()
        art_id = uuid4()
        now = datetime.now(timezone.utc)

        v = _mock_version(
            session_id=session_id,
            snapshot_data={
                "message_ids": [str(msg_id)],
                "file_ids": [],
                "artifact_ids": [str(art_id)],
                "execution_ids": [str(exec_id)],
                "messages": [
                    {
                        "id": str(msg_id),
                        "session_id": str(session_id),
                        "role": "user",
                        "content": "hi",
                        "created_at": now.isoformat(),
                        "updated_at": now.isoformat(),
                    }
                ],
                "executions": [
                    {
                        "id": str(exec_id),
                        "message_id": str(msg_id),
                        "code": "print(1)",
                        "status": "success",
                        "stdout": "1",
                        "stderr": None,
                        "error_message": None,
                        "execution_time_ms": 50,
                        "sandbox_execution_id": None,
                        "created_at": now.isoformat(),
                        "updated_at": now.isoformat(),
                    }
                ],
                "artifacts": [
                    {
                        "id": str(art_id),
                        "session_id": str(session_id),
                        "code_execution_id": str(exec_id),
                        "artifact_type": "plot_png",
                        "filename": "chart.png",
                        "blob_url": "https://blob/chart.png",
                        "file_size": 2048,
                        "mime_type": "image/png",
                        "created_at": now.isoformat(),
                        "updated_at": now.isoformat(),
                    }
                ],
            },
        )

        session = MagicMock()
        session.id = session_id

        call_count = [0]

        def fake_execute(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = v
            elif call_count[0] == 2:
                r.all.return_value = []  # no current messages
            elif call_count[0] == 3:
                r.all.return_value = []  # no current artifacts
            elif call_count[0] == 4:
                r.all.return_value = []  # no current executions
            else:
                r.scalar_one.return_value = session
            return r

        db.execute = AsyncMock(side_effect=fake_execute)

        result = await VersioningService.restore_version(db, v.id)
        assert result is session
        assert db.add.call_count >= 3

    @pytest.mark.asyncio
    async def test_restore_artifact_without_execution(self):
        """Test restoring artifact with null code_execution_id."""
        db = AsyncMock()
        db.commit = AsyncMock()
        db.flush = AsyncMock()
        db.add = MagicMock()

        session_id = uuid4()
        art_id = uuid4()
        now = datetime.now(timezone.utc)

        v = _mock_version(
            session_id=session_id,
            snapshot_data={
                "message_ids": [],
                "file_ids": [],
                "artifact_ids": [str(art_id)],
                "execution_ids": [],
                "messages": [],
                "executions": [],
                "artifacts": [
                    {
                        "id": str(art_id),
                        "session_id": str(session_id),
                        "code_execution_id": None,
                        "artifact_type": "other",
                        "filename": "data.bin",
                        "blob_url": "https://blob/data.bin",
                        "file_size": 100,
                        "mime_type": "application/octet-stream",
                        "created_at": now.isoformat(),
                        "updated_at": now.isoformat(),
                    }
                ],
            },
        )

        session = MagicMock()
        session.id = session_id

        call_count = [0]

        def fake_execute(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = v
            elif call_count[0] <= 4:
                r.all.return_value = []
            else:
                r.scalar_one.return_value = session
            return r

        db.execute = AsyncMock(side_effect=fake_execute)

        result = await VersioningService.restore_version(db, v.id)
        assert result is session


class TestDeleteVersion:
    @pytest.mark.asyncio
    async def test_not_found(self):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        result = await VersioningService.delete_version(db, uuid4())
        assert result is False

    @pytest.mark.asyncio
    async def test_success(self):
        db = AsyncMock()
        db.delete = AsyncMock()
        db.commit = AsyncMock()
        v = _mock_version()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = v
        db.execute = AsyncMock(return_value=mock_result)

        result = await VersioningService.delete_version(db, v.id)
        assert result is True
        db.delete.assert_called_once()


class TestCompareVersions:
    @pytest.mark.asyncio
    async def test_v1_not_found(self):
        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(ValueError, match="not found"):
            await VersioningService.compare_versions(db, uuid4(), uuid4())

    @pytest.mark.asyncio
    async def test_v2_not_found(self):
        db = AsyncMock()
        v1 = _mock_version()

        call_count = [0]

        def fake_execute(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = v1
            else:
                r.scalar_one_or_none.return_value = None
            return r

        db.execute = AsyncMock(side_effect=fake_execute)

        with pytest.raises(ValueError, match="not found"):
            await VersioningService.compare_versions(db, v1.id, uuid4())

    @pytest.mark.asyncio
    async def test_different_sessions(self):
        db = AsyncMock()
        v1 = _mock_version(session_id=uuid4())
        v2 = _mock_version(session_id=uuid4())

        call_count = [0]

        def fake_execute(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = v1
            else:
                r.scalar_one_or_none.return_value = v2
            return r

        db.execute = AsyncMock(side_effect=fake_execute)

        with pytest.raises(ValueError, match="different sessions"):
            await VersioningService.compare_versions(db, v1.id, v2.id)

    @pytest.mark.asyncio
    async def test_success(self):
        db = AsyncMock()
        sid = uuid4()
        msg1 = str(uuid4())
        msg2 = str(uuid4())
        v1 = _mock_version(
            session_id=sid,
            snapshot_data={
                "message_ids": [msg1],
                "file_ids": [],
                "artifact_ids": [],
                "execution_ids": [],
            },
        )
        v2 = _mock_version(
            session_id=sid,
            snapshot_data={
                "message_ids": [msg1, msg2],
                "file_ids": [],
                "artifact_ids": [],
                "execution_ids": [],
            },
        )

        call_count = [0]

        def fake_execute(stmt):
            call_count[0] += 1
            r = MagicMock()
            if call_count[0] == 1:
                r.scalar_one_or_none.return_value = v1
            else:
                r.scalar_one_or_none.return_value = v2
            return r

        db.execute = AsyncMock(side_effect=fake_execute)

        result = await VersioningService.compare_versions(db, v1.id, v2.id)
        assert len(result["differences"]["messages"]["added_in_v2"]) == 1
        assert result["differences"]["messages"]["total_v1"] == 1
        assert result["differences"]["messages"]["total_v2"] == 2
