"""Tests for model __repr__ methods, enums, and SharedExperiment.is_expired."""

from datetime import datetime, timezone, timedelta
from uuid import uuid4
from unittest.mock import MagicMock

from app.models.project import Project
from app.models.session import Session
from app.models.message import Message, MessageRole
from app.models.code_execution import CodeExecution, ExecutionStatus
from app.models.artifact import Artifact, ArtifactType
from app.models.uploaded_file import UploadedFile
from app.models.version import Version
from app.models.shared_experiment import SharedExperiment


class TestProjectModel:
    def test_repr(self):
        p = MagicMock(spec=Project)
        p.id = uuid4()
        p.name = "Test"
        result = Project.__repr__(p)
        assert "Project" in result
        assert "Test" in result


class TestSessionModel:
    def test_repr(self):
        s = MagicMock(spec=Session)
        s.id = uuid4()
        s.name = "Sess"
        s.project_id = uuid4()
        result = Session.__repr__(s)
        assert "Session" in result
        assert "Sess" in result


class TestMessageModel:
    def test_repr(self):
        m = MagicMock(spec=Message)
        m.id = uuid4()
        m.role = MessageRole.USER
        m.session_id = uuid4()
        result = Message.__repr__(m)
        assert "Message" in result

    def test_roles(self):
        assert MessageRole.USER.value == "user"
        assert MessageRole.ASSISTANT.value == "assistant"
        assert MessageRole.SYSTEM.value == "system"


class TestCodeExecutionModel:
    def test_repr(self):
        ce = MagicMock(spec=CodeExecution)
        ce.id = uuid4()
        ce.status = ExecutionStatus.PENDING
        result = CodeExecution.__repr__(ce)
        assert "CodeExecution" in result

    def test_statuses(self):
        assert ExecutionStatus.PENDING.value == "pending"
        assert ExecutionStatus.RUNNING.value == "running"
        assert ExecutionStatus.SUCCESS.value == "success"
        assert ExecutionStatus.FAILED.value == "failed"
        assert ExecutionStatus.CANCELLED.value == "cancelled"


class TestArtifactModel:
    def test_repr(self):
        a = MagicMock(spec=Artifact)
        a.id = uuid4()
        a.artifact_type = ArtifactType.PLOT_PNG
        a.filename = "chart.png"
        result = Artifact.__repr__(a)
        assert "Artifact" in result
        assert "chart.png" in result

    def test_types(self):
        assert ArtifactType.PLOT_PNG.value == "plot_png"
        assert ArtifactType.OTHER.value == "other"


class TestUploadedFileModel:
    def test_repr(self):
        f = MagicMock(spec=UploadedFile)
        f.id = uuid4()
        f.filename = "data.csv"
        result = UploadedFile.__repr__(f)
        assert "UploadedFile" in result
        assert "data.csv" in result


class TestVersionModel:
    def test_repr(self):
        v = MagicMock(spec=Version)
        v.id = uuid4()
        v.name = "v1"
        v.session_id = uuid4()
        result = Version.__repr__(v)
        assert "Version" in result
        assert "v1" in result


class TestSharedExperimentModel:
    def test_repr(self):
        se = MagicMock(spec=SharedExperiment)
        se.id = uuid4()
        se.share_token = "abc123"
        se.is_public = True
        result = SharedExperiment.__repr__(se)
        assert "SharedExperiment" in result

    def test_is_expired_true(self):
        se = MagicMock(spec=SharedExperiment)
        se.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
        result = SharedExperiment.is_expired.fget(se)
        assert result is True

    def test_is_expired_false(self):
        se = MagicMock(spec=SharedExperiment)
        se.expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        result = SharedExperiment.is_expired.fget(se)
        assert result is False
