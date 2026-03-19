"""Tests for MIME utility mappings and helpers."""

from app.utils.mime import (
    MIME_TO_EXTENSION,
    FORMAT_TO_ARTIFACT_TYPE,
    MIME_TO_ARTIFACT_TYPE,
    get_extension_from_mime,
    get_mime_from_extension,
    map_artifact_type,
    get_artifact_extension,
)
from app.models.artifact import ArtifactType


class TestMimeToExtension:
    def test_png(self):
        assert get_extension_from_mime("image/png") == "png"

    def test_svg(self):
        assert get_extension_from_mime("image/svg+xml") == "svg"

    def test_html(self):
        assert get_extension_from_mime("text/html") == "html"

    def test_json(self):
        assert get_extension_from_mime("application/json") == "json"

    def test_csv(self):
        assert get_extension_from_mime("text/csv") == "csv"

    def test_unknown_returns_bin(self):
        assert get_extension_from_mime("application/x-unknown") == "bin"


class TestExtensionToMime:
    def test_csv(self):
        assert get_mime_from_extension(".csv") == "text/csv"

    def test_json(self):
        assert get_mime_from_extension(".json") == "application/json"

    def test_png(self):
        assert get_mime_from_extension(".png") == "image/png"

    def test_unknown_returns_octet_stream(self):
        assert get_mime_from_extension(".xyz") == "application/octet-stream"


class TestMapArtifactType:
    def test_format_hint_priority(self):
        result = map_artifact_type("text/plain", "png")
        assert result == ArtifactType.PLOT_PNG

    def test_mime_fallback(self):
        result = map_artifact_type("image/png", "")
        assert result == ArtifactType.PLOT_PNG

    def test_html_format(self):
        result = map_artifact_type("", "html")
        assert result == ArtifactType.PLOT_HTML

    def test_table_html(self):
        result = map_artifact_type("", "table_html")
        assert result == ArtifactType.TABLE_HTML

    def test_csv_format(self):
        result = map_artifact_type("", "csv")
        assert result == ArtifactType.TABLE_CSV

    def test_json_mime(self):
        result = map_artifact_type("application/json", "")
        assert result == ArtifactType.JSON

    def test_text_mime(self):
        result = map_artifact_type("text/plain", "")
        assert result == ArtifactType.TEXT

    def test_unknown_returns_other(self):
        result = map_artifact_type("application/x-unknown", "unknown_format")
        assert result == ArtifactType.OTHER


class TestGetArtifactExtension:
    def test_format_hint_returned(self):
        assert get_artifact_extension("image/png", "svg") == "svg"

    def test_mime_fallback(self):
        assert get_artifact_extension("image/png", "") == "png"

    def test_unknown_mime_returns_txt(self):
        assert get_artifact_extension("application/x-unknown", "") == "txt"


class TestMappingConsistency:
    def test_all_mime_to_extension_keys_in_artifact_type(self):
        for mime in MIME_TO_EXTENSION:
            assert mime in MIME_TO_ARTIFACT_TYPE

    def test_format_to_artifact_covers_extensions(self):
        expected_formats = {"png", "svg", "html", "json", "csv"}
        assert expected_formats.issubset(set(FORMAT_TO_ARTIFACT_TYPE.keys()))
