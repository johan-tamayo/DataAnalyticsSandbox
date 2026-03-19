"""Tests for Pydantic schema validation across all schema modules."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.schemas.session import (
    SessionCreate,
    SessionUpdate,
    SessionResponse,
    SessionDetailResponse,
    RecentSessionResponse,
)
from app.schemas.message import (
    MessageCreate,
    MessageResponse,
    CodeExecutionNested,
    ArtifactNested,
)
from app.schemas.artifact import ArtifactCreate, ArtifactDownloadResponse
from app.schemas.execution import ExecutionCreate, ExecutionUpdate
from app.schemas.file import FileUploadResponse, FileResponse
from app.schemas.version import VersionCreate, VersionSnapshotData
from app.schemas.shared import ShareCreate, ForkResponse
from app.models.message import MessageRole
from app.models.code_execution import ExecutionStatus
from app.models.artifact import ArtifactType


class TestProjectSchemas:
    def test_create_valid(self):
        p = ProjectCreate(name="My Project", description="desc")
        assert p.name == "My Project"
        assert p.description == "desc"

    def test_create_name_required(self):
        with pytest.raises(ValidationError):
            ProjectCreate(description="no name")

    def test_create_name_min_length(self):
        with pytest.raises(ValidationError):
            ProjectCreate(name="")

    def test_create_name_max_length(self):
        with pytest.raises(ValidationError):
            ProjectCreate(name="x" * 256)

    def test_create_description_optional(self):
        p = ProjectCreate(name="proj")
        assert p.description is None

    def test_update_all_optional(self):
        u = ProjectUpdate()
        assert u.name is None
        assert u.description is None

    def test_update_name_only(self):
        u = ProjectUpdate(name="new name")
        assert u.name == "new name"

    def test_response(self):
        now = datetime.now(timezone.utc)
        r = ProjectResponse(
            id=uuid4(), name="proj", description=None, created_at=now, updated_at=now
        )
        assert r.name == "proj"


class TestSessionSchemas:
    def test_create_valid(self):
        s = SessionCreate(name="Session 1")
        assert s.name == "Session 1"

    def test_create_name_required(self):
        with pytest.raises(ValidationError):
            SessionCreate()

    def test_update_all_optional(self):
        u = SessionUpdate()
        assert u.name is None

    def test_response(self):
        now = datetime.now(timezone.utc)
        r = SessionResponse(
            id=uuid4(),
            project_id=uuid4(),
            name="sess",
            description=None,
            created_at=now,
            updated_at=now,
        )
        assert r.name == "sess"

    def test_detail_response(self):
        now = datetime.now(timezone.utc)
        d = SessionDetailResponse(
            id=uuid4(),
            project_id=uuid4(),
            name="sess",
            description=None,
            created_at=now,
            updated_at=now,
            message_count=5,
            file_count=2,
            artifact_count=3,
        )
        assert d.message_count == 5
        assert d.file_count == 2
        assert d.artifact_count == 3

    def test_detail_response_defaults(self):
        now = datetime.now(timezone.utc)
        d = SessionDetailResponse(
            id=uuid4(),
            project_id=uuid4(),
            name="sess",
            description=None,
            created_at=now,
            updated_at=now,
        )
        assert d.message_count == 0
        assert d.file_count == 0
        assert d.artifact_count == 0

    def test_recent_session_response(self):
        now = datetime.now(timezone.utc)
        r = RecentSessionResponse(
            id=uuid4(),
            project_id=uuid4(),
            name="sess",
            description=None,
            created_at=now,
            updated_at=now,
            project_name="My Project",
        )
        assert r.project_name == "My Project"


class TestMessageSchemas:
    def test_create_valid(self):
        m = MessageCreate(role=MessageRole.USER, content="Hello")
        assert m.role == MessageRole.USER
        assert m.content == "Hello"

    def test_create_role_required(self):
        with pytest.raises(ValidationError):
            MessageCreate(content="no role")

    def test_create_content_min_length(self):
        with pytest.raises(ValidationError):
            MessageCreate(role=MessageRole.USER, content="")

    def test_all_roles_valid(self):
        for role in MessageRole:
            m = MessageCreate(role=role, content="msg")
            assert m.role == role

    def test_artifact_nested(self):
        a = ArtifactNested(
            id=uuid4(),
            artifact_type=ArtifactType.PLOT_PNG,
            filename="plot.png",
            blob_url="https://example.com/plot.png",
            file_size=1024,
            mime_type="image/png",
        )
        assert a.artifact_type == ArtifactType.PLOT_PNG

    def test_code_execution_nested(self):
        ce = CodeExecutionNested(
            id=uuid4(),
            code="print(1)",
            status=ExecutionStatus.SUCCESS,
            stdout="1\n",
            artifacts=[],
        )
        assert ce.status == ExecutionStatus.SUCCESS
        assert ce.artifacts == []

    def test_message_response_with_execution(self):
        now = datetime.now(timezone.utc)
        ce = CodeExecutionNested(
            id=uuid4(),
            code="print(1)",
            status=ExecutionStatus.SUCCESS,
            artifacts=[],
        )
        r = MessageResponse(
            id=uuid4(),
            session_id=uuid4(),
            role=MessageRole.ASSISTANT,
            content="Here is code",
            code_execution=ce,
            created_at=now,
            updated_at=now,
        )
        assert r.code_execution is not None
        assert r.code_execution.code == "print(1)"


class TestArtifactSchemas:
    def test_create_valid(self):
        a = ArtifactCreate(
            artifact_type=ArtifactType.PLOT_PNG,
            filename="chart.png",
            mime_type="image/png",
            session_id=uuid4(),
            blob_url="https://blob/chart.png",
            file_size=2048,
        )
        assert a.file_size == 2048

    def test_create_file_size_must_be_positive(self):
        with pytest.raises(ValidationError):
            ArtifactCreate(
                artifact_type=ArtifactType.PLOT_PNG,
                filename="chart.png",
                mime_type="image/png",
                session_id=uuid4(),
                blob_url="https://blob/chart.png",
                file_size=0,
            )

    def test_download_response(self):
        d = ArtifactDownloadResponse(
            artifact_id=uuid4(), download_url="https://example.com/download"
        )
        assert d.expires_at is None


class TestExecutionSchemas:
    def test_create_valid(self):
        e = ExecutionCreate(code="print(1)", message_id=uuid4())
        assert e.code == "print(1)"

    def test_create_code_min_length(self):
        with pytest.raises(ValidationError):
            ExecutionCreate(code="", message_id=uuid4())

    def test_update_all_optional(self):
        u = ExecutionUpdate()
        assert u.status is None
        assert u.stdout is None

    def test_update_with_status(self):
        u = ExecutionUpdate(status=ExecutionStatus.FAILED, error_message="OOM")
        assert u.status == ExecutionStatus.FAILED
        assert u.error_message == "OOM"

    def test_all_statuses_valid(self):
        for status in ExecutionStatus:
            u = ExecutionUpdate(status=status)
            assert u.status == status


class TestFileSchemas:
    def test_upload_response(self):
        now = datetime.now(timezone.utc)
        f = FileUploadResponse(
            id=uuid4(),
            filename="data.csv",
            original_filename="My Data.csv",
            file_size=4096,
            mime_type="text/csv",
            blob_url="https://blob/data.csv",
            created_at=now,
        )
        assert f.original_filename == "My Data.csv"

    def test_file_response(self):
        now = datetime.now(timezone.utc)
        f = FileResponse(
            id=uuid4(),
            filename="data.csv",
            original_filename="data.csv",
            file_size=4096,
            mime_type="text/csv",
            blob_url="https://blob/data.csv",
            created_at=now,
            session_id=uuid4(),
            file_metadata={"row_count": 100},
            updated_at=now,
        )
        assert f.file_metadata["row_count"] == 100


class TestVersionSchemas:
    def test_create_valid(self):
        v = VersionCreate(name="v1.0", description="First version")
        assert v.name == "v1.0"

    def test_create_name_required(self):
        with pytest.raises(ValidationError):
            VersionCreate(description="no name")

    def test_create_name_min_length(self):
        with pytest.raises(ValidationError):
            VersionCreate(name="")

    def test_snapshot_data_defaults(self):
        s = VersionSnapshotData()
        assert s.message_ids == []
        assert s.file_ids == []
        assert s.artifact_ids == []
        assert s.execution_ids == []

    def test_snapshot_data_with_ids(self):
        ids = [uuid4(), uuid4()]
        s = VersionSnapshotData(message_ids=ids)
        assert len(s.message_ids) == 2


class TestShareSchemas:
    def test_create_valid(self):
        s = ShareCreate(message_id=uuid4(), title="Shared Analysis")
        assert s.title == "Shared Analysis"

    def test_create_message_id_required(self):
        with pytest.raises(ValidationError):
            ShareCreate(title="no message")

    def test_create_title_optional(self):
        s = ShareCreate(message_id=uuid4())
        assert s.title is None

    def test_fork_response(self):
        f = ForkResponse(
            project_id=uuid4(),
            session_id=uuid4(),
            session_name="Forked Session",
            message_count=10,
            file_count=2,
        )
        assert f.session_name == "Forked Session"
        assert f.message_count == 10
