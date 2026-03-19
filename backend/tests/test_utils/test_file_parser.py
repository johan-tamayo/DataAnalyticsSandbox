"""Tests for the FileParser utility and sanitize_value."""

import io

import numpy as np
import pandas as pd
import pytest

from app.utils.file_parser import (
    FileParser,
    sanitize_value,
    parse_file,
    extract_file_schema,
)
from app.utils.exceptions import FileParsingException


class TestSanitizeValue:
    def test_none(self):
        assert sanitize_value(None) is None

    def test_nan(self):
        assert sanitize_value(float("nan")) is None

    def test_inf(self):
        assert sanitize_value(float("inf")) is None

    def test_neg_inf(self):
        assert sanitize_value(float("-inf")) is None

    def test_pandas_na(self):
        assert sanitize_value(pd.NA) is None

    def test_pandas_nat(self):
        assert sanitize_value(pd.NaT) is None

    def test_numpy_integer(self):
        val = np.int64(42)
        result = sanitize_value(val)
        assert result == 42
        assert isinstance(result, int)

    def test_numpy_float(self):
        val = np.float64(3.14)
        result = sanitize_value(val)
        assert result == pytest.approx(3.14)
        assert isinstance(result, float)

    def test_numpy_bool(self):
        val = np.bool_(True)
        result = sanitize_value(val)
        assert result is True
        assert isinstance(result, bool)

    def test_numpy_array_raises(self):
        val = np.array([1, 2, 3])
        with pytest.raises(ValueError):
            sanitize_value(val)

    def test_numpy_nan(self):
        val = np.float64("nan")
        assert sanitize_value(val) is None

    def test_regular_int(self):
        assert sanitize_value(42) == 42

    def test_regular_float(self):
        assert sanitize_value(3.14) == pytest.approx(3.14)

    def test_regular_string(self):
        assert sanitize_value("hello") == "hello"


class TestDetectFileType:
    def test_csv(self):
        assert FileParser.detect_file_type("data.csv") == "csv"

    def test_tsv(self):
        assert FileParser.detect_file_type("data.tsv") == "tsv"

    def test_txt(self):
        assert FileParser.detect_file_type("data.txt") == "csv"

    def test_xlsx(self):
        assert FileParser.detect_file_type("data.xlsx") == "excel"

    def test_xls(self):
        assert FileParser.detect_file_type("data.xls") == "excel"

    def test_unsupported(self):
        with pytest.raises(FileParsingException, match="Unsupported file type"):
            FileParser.detect_file_type("data.json")

    def test_no_extension(self):
        with pytest.raises(FileParsingException):
            FileParser.detect_file_type("data")

    def test_case_insensitive(self):
        assert FileParser.detect_file_type("DATA.CSV") == "csv"

    def test_nested_path(self):
        assert FileParser.detect_file_type("folder/subfolder/data.csv") == "csv"


class TestParseCSV:
    def test_bytes_input(self):
        csv_bytes = b"name,age\nAlice,30\nBob,25"
        df = FileParser.parse_csv(csv_bytes)
        assert len(df) == 2
        assert list(df.columns) == ["name", "age"]

    def test_bytesio_input(self):
        csv_bytes = io.BytesIO(b"a,b,c\n1,2,3\n4,5,6")
        df = FileParser.parse_csv(csv_bytes)
        assert len(df) == 2
        assert len(df.columns) == 3

    def test_tsv_delimiter(self):
        tsv_bytes = b"name\tage\nAlice\t30"
        df = FileParser.parse_csv(tsv_bytes, delimiter="\t")
        assert len(df) == 1
        assert "name" in df.columns
        assert "age" in df.columns

    def test_invalid_csv(self):
        with pytest.raises(FileParsingException, match="Failed to parse CSV"):
            FileParser.parse_csv(b"")


class TestParseFile:
    def test_csv(self):
        df = FileParser.parse_file(b"x,y\n1,2\n3,4", "data.csv")
        assert len(df) == 2

    def test_tsv(self):
        df = FileParser.parse_file(b"x\ty\n1\t2", "data.tsv")
        assert len(df) == 1

    def test_unsupported_raises(self):
        with pytest.raises(FileParsingException):
            FileParser.parse_file(b"data", "file.json")


class TestExtractSchema:
    @pytest.fixture
    def sample_df(self):
        return pd.DataFrame(
            {
                "name": ["Alice", "Bob", "Charlie"],
                "age": [30, 25, 35],
                "score": [88.5, 92.0, None],
            }
        )

    def test_row_count(self, sample_df):
        schema = FileParser.extract_schema(sample_df)
        assert schema["row_count"] == 3

    def test_column_count(self, sample_df):
        schema = FileParser.extract_schema(sample_df)
        assert schema["column_count"] == 3

    def test_columns_list(self, sample_df):
        schema = FileParser.extract_schema(sample_df)
        col_names = [c["name"] for c in schema["columns"]]
        assert col_names == ["name", "age", "score"]

    def test_numeric_stats(self, sample_df):
        schema = FileParser.extract_schema(sample_df)
        age_col = next(c for c in schema["columns"] if c["name"] == "age")
        assert "stats" in age_col
        assert age_col["stats"]["min"] == 25
        assert age_col["stats"]["max"] == 35

    def test_non_numeric_no_stats(self, sample_df):
        schema = FileParser.extract_schema(sample_df)
        name_col = next(c for c in schema["columns"] if c["name"] == "name")
        assert "stats" not in name_col

    def test_null_count(self, sample_df):
        schema = FileParser.extract_schema(sample_df)
        score_col = next(c for c in schema["columns"] if c["name"] == "score")
        assert score_col["null_count"] == 1
        assert score_col["null_percentage"] == pytest.approx(100 / 3)

    def test_unique_count(self, sample_df):
        schema = FileParser.extract_schema(sample_df)
        name_col = next(c for c in schema["columns"] if c["name"] == "name")
        assert name_col["unique_count"] == 3

    def test_memory_usage(self, sample_df):
        schema = FileParser.extract_schema(sample_df)
        assert schema["memory_usage_bytes"] > 0


class TestGetPreview:
    def test_default_rows(self):
        df = pd.DataFrame({"x": range(20)})
        preview = FileParser.get_preview(df)
        assert preview["preview_rows"] == 10
        assert preview["total_rows"] == 20
        assert len(preview["rows"]) == 10

    def test_custom_rows(self):
        df = pd.DataFrame({"x": range(20)})
        preview = FileParser.get_preview(df, n_rows=5)
        assert preview["preview_rows"] == 5
        assert len(preview["rows"]) == 5

    def test_fewer_rows_than_requested(self):
        df = pd.DataFrame({"x": [1, 2]})
        preview = FileParser.get_preview(df, n_rows=10)
        assert preview["preview_rows"] == 2
        assert preview["total_rows"] == 2

    def test_nan_sanitized(self):
        df = pd.DataFrame({"x": [1.0, float("nan"), 3.0]})
        preview = FileParser.get_preview(df)
        assert preview["rows"][1]["x"] is None


class TestSanitizeSingleElementArray:
    def test_zero_d_ndarray(self):
        result = sanitize_value(np.array(5.0))
        assert result == 5.0

    def test_1d_ndarray(self):
        """Multi-element arrays raise ValueError from pd.isna."""
        with pytest.raises(ValueError):
            sanitize_value(np.array([1.0, 2.0]))


class TestParseExcel:
    def test_valid_excel(self, tmp_path):
        import openpyxl

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["name", "age"])
        ws.append(["Alice", 30])
        path = tmp_path / "test.xlsx"
        wb.save(path)

        with open(path, "rb") as f:
            df = FileParser.parse_excel(f.read())
        assert len(df) == 1
        assert "name" in df.columns

    def test_invalid_excel(self):
        with pytest.raises(FileParsingException, match="Failed to parse Excel"):
            FileParser.parse_excel(b"not an excel file")


class TestParseFileExcel:
    def test_parse_file_excel(self, tmp_path):
        import openpyxl

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["x", "y"])
        ws.append([1, 2])
        path = tmp_path / "data.xlsx"
        wb.save(path)

        with open(path, "rb") as f:
            df = FileParser.parse_file(f.read(), "data.xlsx")
        assert len(df) == 1


class TestParseFileUnknown:
    def test_unknown_type_after_detect(self):
        """Cover the else branch that returns 'unknown'."""
        with pytest.raises(FileParsingException):
            FileParser.parse_file(b"data", "file.pdf")


class TestConvenienceFunctions:
    def test_parse_file(self):
        df = parse_file(b"a,b\n1,2", "test.csv")
        assert len(df) == 1

    def test_extract_file_schema(self):
        schema = extract_file_schema(b"a,b\n1,2\n3,4", "data.csv")
        assert schema["row_count"] == 2
        assert schema["column_count"] == 2
        assert "preview" in schema
        assert len(schema["preview"]["rows"]) == 2
