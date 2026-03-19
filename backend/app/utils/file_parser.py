"""File parsing utilities for data files (CSV, TSV, Excel)"""

import io
import math
from typing import Dict, Any, BinaryIO
from pathlib import Path

import pandas as pd
import numpy as np

from app.utils.exceptions import FileParsingException
from app.utils.logger import get_logger

logger = get_logger(__name__)


def sanitize_value(value: Any) -> Any:
    """
    Convert NaN, inf, and numpy types to JSON-serializable values.

    Args:
        value: Value to sanitize

    Returns:
        Sanitized value (None if NaN/inf, native Python types for numpy types)
    """
    if value is None:
        return None

    # Handle pandas NA/None
    if pd.isna(value):
        return None

    # Convert numpy types to native Python types
    if isinstance(value, (np.integer, np.floating)):
        value = value.item()
    elif isinstance(value, np.bool_):
        value = bool(value)
    elif isinstance(value, np.ndarray):
        value = value.tolist()

    # Handle float NaN and inf
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None

    return value


class FileParser:
    """Parser for data files with schema extraction"""

    SUPPORTED_EXTENSIONS = {".csv", ".tsv", ".txt", ".xlsx", ".xls"}
    MAX_PREVIEW_ROWS = 10

    @staticmethod
    def detect_file_type(filename: str) -> str:
        """
        Detect file type from filename

        Args:
            filename: Name of the file

        Returns:
            File type (csv, tsv, excel)

        Raises:
            FileParsingException: If file type is not supported
        """
        ext = Path(filename).suffix.lower()

        if ext not in FileParser.SUPPORTED_EXTENSIONS:
            raise FileParsingException(
                f"Unsupported file type: {ext}", details={"filename": filename, "extension": ext}
            )

        if ext in {".xlsx", ".xls"}:
            return "excel"
        elif ext == ".tsv":
            return "tsv"
        elif ext in {".csv", ".txt"}:
            return "csv"

        return "unknown"  # pragma: no cover

    @staticmethod
    def parse_csv(file_content: bytes | BinaryIO, delimiter: str = ",") -> pd.DataFrame:
        """
        Parse CSV/TSV file content

        Args:
            file_content: File content as bytes or file-like object
            delimiter: Column delimiter (default: comma)

        Returns:
            Pandas DataFrame

        Raises:
            FileParsingException: If parsing fails
        """
        try:
            if isinstance(file_content, bytes):
                file_content = io.BytesIO(file_content)

            df = pd.read_csv(file_content, delimiter=delimiter)
            logger.info(
                f"Successfully parsed CSV file with {len(df)} rows and {len(df.columns)} columns"
            )
            return df
        except Exception as e:
            logger.error(f"Failed to parse CSV file: {str(e)}")
            raise FileParsingException(
                f"Failed to parse CSV file: {str(e)}", details={"error": str(e)}
            )

    @staticmethod
    def parse_excel(file_content: bytes | BinaryIO, sheet_name: int | str = 0) -> pd.DataFrame:
        """
        Parse Excel file content

        Args:
            file_content: File content as bytes or file-like object
            sheet_name: Sheet name or index (default: 0)

        Returns:
            Pandas DataFrame

        Raises:
            FileParsingException: If parsing fails
        """
        try:
            if isinstance(file_content, bytes):
                file_content = io.BytesIO(file_content)

            df = pd.read_excel(file_content, sheet_name=sheet_name, engine="openpyxl")
            logger.info(
                f"Successfully parsed Excel file with {len(df)} rows and {len(df.columns)} columns"
            )
            return df
        except Exception as e:
            logger.error(f"Failed to parse Excel file: {str(e)}")
            raise FileParsingException(
                f"Failed to parse Excel file: {str(e)}", details={"error": str(e)}
            )

    @staticmethod
    def parse_file(file_content: bytes | BinaryIO, filename: str) -> pd.DataFrame:
        """
        Parse file based on file type

        Args:
            file_content: File content as bytes or file-like object
            filename: Name of the file

        Returns:
            Pandas DataFrame

        Raises:
            FileParsingException: If parsing fails
        """
        file_type = FileParser.detect_file_type(filename)

        if file_type == "csv":
            return FileParser.parse_csv(file_content, delimiter=",")
        elif file_type == "tsv":
            return FileParser.parse_csv(file_content, delimiter="\t")
        elif file_type == "excel":
            return FileParser.parse_excel(file_content)
        else:  # pragma: no cover
            raise FileParsingException(
                f"Unsupported file type: {file_type}",
                details={"filename": filename, "file_type": file_type},
            )

    @staticmethod
    def extract_schema(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Extract schema information from DataFrame

        Args:
            df: Pandas DataFrame

        Returns:
            Dictionary containing schema information
        """
        schema = {
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": [],
            "memory_usage_bytes": int(df.memory_usage(deep=True).sum()),
        }

        for col in df.columns:
            col_info = {
                "name": str(col),
                "dtype": str(df[col].dtype),
                "null_count": int(df[col].isnull().sum()),
                "null_percentage": float(df[col].isnull().sum() / len(df) * 100),
                "unique_count": int(df[col].nunique()),
            }

            if pd.api.types.is_numeric_dtype(df[col]):
                col_info["stats"] = {
                    "min": sanitize_value(df[col].min()),
                    "max": sanitize_value(df[col].max()),
                    "mean": sanitize_value(df[col].mean()),
                    "median": sanitize_value(df[col].median()),
                    "std": sanitize_value(df[col].std()),
                }

            schema["columns"].append(col_info)

        return schema

    @staticmethod
    def get_preview(df: pd.DataFrame, n_rows: int = MAX_PREVIEW_ROWS) -> Dict[str, Any]:
        """
        Get a preview of the DataFrame

        Args:
            df: Pandas DataFrame
            n_rows: Number of rows to preview

        Returns:
            Dictionary containing preview data
        """
        preview_df = df.head(n_rows)

        # Convert to dict and sanitize NaN values for JSON compatibility
        rows = preview_df.to_dict(orient="records")
        sanitized_rows = [{k: sanitize_value(v) for k, v in row.items()} for row in rows]

        return {
            "rows": sanitized_rows,
            "total_rows": len(df),
            "preview_rows": len(preview_df),
        }


def parse_file(file_content: bytes | BinaryIO, filename: str) -> pd.DataFrame:
    """
    Convenience function to parse a file

    Args:
        file_content: File content as bytes or file-like object
        filename: Name of the file

    Returns:
        Pandas DataFrame
    """
    return FileParser.parse_file(file_content, filename)


def extract_file_schema(file_content: bytes | BinaryIO, filename: str) -> Dict[str, Any]:
    """
    Convenience function to extract schema from a file

    Args:
        file_content: File content as bytes or file-like object
        filename: Name of the file

    Returns:
        Dictionary containing schema information
    """
    df = parse_file(file_content, filename)
    schema = FileParser.extract_schema(df)
    schema["preview"] = FileParser.get_preview(df)
    return schema
