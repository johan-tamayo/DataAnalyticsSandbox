"""Shared MIME-type / extension / artifact-type mappings"""

from app.models.artifact import ArtifactType

# MIME type -> file extension (without dot)
MIME_TO_EXTENSION: dict[str, str] = {
    "image/png": "png",
    "image/svg+xml": "svg",
    "text/html": "html",
    "application/json": "json",
    "text/plain": "txt",
    "text/csv": "csv",
}

# File extension (without dot) -> MIME type
EXTENSION_TO_MIME: dict[str, str] = {
    ".csv": "text/csv",
    ".json": "application/json",
    ".html": "text/html",
    ".txt": "text/plain",
    ".png": "image/png",
    ".svg": "image/svg+xml",
}

# Format hint -> ArtifactType
FORMAT_TO_ARTIFACT_TYPE: dict[str, ArtifactType] = {
    "png": ArtifactType.PLOT_PNG,
    "svg": ArtifactType.PLOT_SVG,
    "html": ArtifactType.PLOT_HTML,
    "table_html": ArtifactType.TABLE_HTML,
    "json": ArtifactType.JSON,
    "csv": ArtifactType.TABLE_CSV,
}

# MIME type -> ArtifactType
MIME_TO_ARTIFACT_TYPE: dict[str, ArtifactType] = {
    "image/png": ArtifactType.PLOT_PNG,
    "image/svg+xml": ArtifactType.PLOT_SVG,
    "text/html": ArtifactType.PLOT_HTML,
    "application/json": ArtifactType.JSON,
    "text/plain": ArtifactType.TEXT,
    "text/csv": ArtifactType.TABLE_CSV,
}


def get_extension_from_mime(mime_type: str) -> str:
    """Return a file extension (without dot) for the given MIME type."""
    return MIME_TO_EXTENSION.get(mime_type, "bin")


def get_mime_from_extension(ext: str) -> str:
    """Return a MIME type for the given file extension (with dot)."""
    return EXTENSION_TO_MIME.get(ext, "application/octet-stream")


def map_artifact_type(mime_type: str, format_hint: str) -> ArtifactType:
    """Map a MIME type and/or format hint to an ArtifactType enum value."""
    if format_hint in FORMAT_TO_ARTIFACT_TYPE:
        return FORMAT_TO_ARTIFACT_TYPE[format_hint]
    if mime_type in MIME_TO_ARTIFACT_TYPE:
        return MIME_TO_ARTIFACT_TYPE[mime_type]
    return ArtifactType.OTHER


def get_artifact_extension(mime_type: str, format_hint: str) -> str:
    """Return a file extension for the given artifact type/format."""
    if format_hint:
        return format_hint
    return MIME_TO_EXTENSION.get(mime_type, "txt")
