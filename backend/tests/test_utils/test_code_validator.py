"""Tests for the CodeValidator utility."""

import pytest

from app.utils.code_validator import CodeValidator, validate_code, is_safe_code
from app.utils.exceptions import ValidationException


class TestParseCode:
    def test_valid_python(self):
        tree = CodeValidator.parse_code("x = 1 + 2")
        assert tree is not None

    def test_multiline(self):
        code = "import pandas as pd\ndf = pd.DataFrame()\nprint(df)"
        tree = CodeValidator.parse_code(code)
        assert tree is not None

    def test_syntax_error_raises(self):
        with pytest.raises(ValidationException, match="Invalid Python syntax"):
            CodeValidator.parse_code("def foo(")

    def test_syntax_error_details(self):
        try:
            CodeValidator.parse_code("if True\n  pass")
        except ValidationException as exc:
            assert "line" in exc.details
            assert exc.details["line"] is not None


class TestExtractImports:
    def test_import_statement(self):
        tree = CodeValidator.parse_code("import pandas")
        imports = CodeValidator.extract_imports(tree)
        assert "pandas" in imports

    def test_from_import(self):
        tree = CodeValidator.parse_code("from sklearn.model_selection import train_test_split")
        imports = CodeValidator.extract_imports(tree)
        assert "sklearn" in imports

    def test_multiple_imports(self):
        code = "import numpy\nimport pandas\nfrom scipy import stats"
        tree = CodeValidator.parse_code(code)
        imports = CodeValidator.extract_imports(tree)
        assert set(imports) == {"numpy", "pandas", "scipy"}

    def test_dotted_import(self):
        tree = CodeValidator.parse_code("import os.path")
        imports = CodeValidator.extract_imports(tree)
        assert "os" in imports

    def test_no_imports(self):
        tree = CodeValidator.parse_code("x = 42")
        imports = CodeValidator.extract_imports(tree)
        assert imports == []


class TestCheckDangerousImports:
    def test_safe_imports(self):
        result = CodeValidator.check_dangerous_imports(["pandas", "numpy", "matplotlib"])
        assert result == []

    def test_dangerous_os(self):
        result = CodeValidator.check_dangerous_imports(["os"])
        assert "os" in result

    def test_dangerous_subprocess(self):
        result = CodeValidator.check_dangerous_imports(["subprocess"])
        assert "subprocess" in result

    def test_mixed(self):
        result = CodeValidator.check_dangerous_imports(["pandas", "os", "numpy", "socket"])
        assert set(result) == {"os", "socket"}

    def test_all_dangerous(self):
        for imp in CodeValidator.DANGEROUS_IMPORTS:
            result = CodeValidator.check_dangerous_imports([imp])
            assert imp in result


class TestCheckDangerousBuiltins:
    def test_eval_detected(self):
        tree = CodeValidator.parse_code("eval('1+1')")
        result = CodeValidator.check_dangerous_builtins(tree)
        assert "eval" in result

    def test_exec_detected(self):
        tree = CodeValidator.parse_code("exec('print(1)')")
        result = CodeValidator.check_dangerous_builtins(tree)
        assert "exec" in result

    def test_open_detected(self):
        tree = CodeValidator.parse_code("f = open('file.txt')")
        result = CodeValidator.check_dangerous_builtins(tree)
        assert "open" in result

    def test_safe_code(self):
        tree = CodeValidator.parse_code("x = [1, 2, 3]\nprint(sum(x))")
        result = CodeValidator.check_dangerous_builtins(tree)
        assert result == []

    def test_name_reference_detected(self):
        tree = CodeValidator.parse_code("fn = eval")
        result = CodeValidator.check_dangerous_builtins(tree)
        assert "eval" in result


class TestCheckFileOperations:
    def test_open_detected(self):
        tree = CodeValidator.parse_code("f = open('data.csv', 'r')")
        assert CodeValidator.check_file_operations(tree) is True

    def test_no_file_ops(self):
        tree = CodeValidator.parse_code("x = [1, 2, 3]")
        assert CodeValidator.check_file_operations(tree) is False

    def test_method_open_not_detected(self):
        tree = CodeValidator.parse_code("obj.open('file')")
        assert CodeValidator.check_file_operations(tree) is False


class TestValidateSyntax:
    def test_valid(self):
        is_valid, error = CodeValidator.validate_syntax("print('hello')")
        assert is_valid is True
        assert error is None

    def test_invalid(self):
        is_valid, error = CodeValidator.validate_syntax("def foo(:")
        assert is_valid is False
        assert error is not None
        assert "Syntax error" in error

    def test_empty_string(self):
        is_valid, error = CodeValidator.validate_syntax("")
        assert is_valid is True
        assert error is None


class TestValidateSafety:
    def test_safe_code(self):
        code = "import pandas as pd\ndf = pd.DataFrame({'a': [1,2,3]})\nprint(df)"
        is_safe, warnings = CodeValidator.validate_safety(code)
        assert is_safe is True
        assert warnings == []

    def test_unsafe_imports(self):
        code = "import os\nos.system('rm -rf /')"
        is_safe, warnings = CodeValidator.validate_safety(code)
        assert is_safe is False
        assert any("Dangerous imports" in w for w in warnings)

    def test_unsafe_builtins(self):
        code = 'eval(\'__import__("os").system("ls")\')'
        is_safe, warnings = CodeValidator.validate_safety(code)
        assert is_safe is False
        assert any("Dangerous builtins" in w for w in warnings)

    def test_file_operations(self):
        code = "f = open('secret.txt', 'r')\ndata = f.read()"
        is_safe, warnings = CodeValidator.validate_safety(code)
        assert is_safe is False
        assert any("File operations" in w for w in warnings)

    def test_syntax_error_returns_unsafe(self):
        is_safe, warnings = CodeValidator.validate_safety("def foo(:")
        assert is_safe is False
        assert any("syntax errors" in w for w in warnings)

    def test_strict_mode_disallowed_imports(self):
        code = "import some_unknown_lib\nprint(1)"
        is_safe, warnings = CodeValidator.validate_safety(code, strict=True)
        assert is_safe is False
        assert any("Disallowed imports" in w for w in warnings)

    def test_strict_mode_allowed_imports(self):
        code = "import pandas\nimport numpy\nimport math"
        is_safe, warnings = CodeValidator.validate_safety(code, strict=True)
        assert is_safe is True
        assert warnings == []


class TestValidateCode:
    def test_valid_safe_code(self):
        result = CodeValidator.validate_code("import pandas\nprint(1)")
        assert result["valid"] is True
        assert result["safe"] is True
        assert result["errors"] == []
        assert result["warnings"] == []

    def test_invalid_syntax(self):
        result = CodeValidator.validate_code("def foo(:")
        assert result["valid"] is False
        assert len(result["errors"]) > 0

    def test_valid_but_unsafe(self):
        result = CodeValidator.validate_code("import os\nos.remove('file')")
        assert result["valid"] is True
        assert result["safe"] is False
        assert len(result["warnings"]) > 0

    def test_strict_mode(self):
        result = CodeValidator.validate_code("import requests", strict=True)
        assert result["safe"] is False


class TestExtractCodeBlocks:
    def test_single_block(self):
        text = "Here is some code:\n```python\nprint('hello')\n```"
        blocks = CodeValidator.extract_code_blocks(text)
        assert len(blocks) == 1
        assert "print('hello')" in blocks[0]

    def test_block_without_language(self):
        text = "Code:\n```\nx = 1\n```"
        blocks = CodeValidator.extract_code_blocks(text)
        assert len(blocks) == 1
        assert "x = 1" in blocks[0]

    def test_multiple_blocks(self):
        text = "```python\nprint(1)\n```\nText\n```python\nprint(2)\n```"
        blocks = CodeValidator.extract_code_blocks(text)
        assert len(blocks) == 2

    def test_no_blocks(self):
        text = "Just some text without code blocks"
        blocks = CodeValidator.extract_code_blocks(text)
        assert blocks == []


class TestCleanCode:
    def test_strips_whitespace(self):
        code = "  \n  print('hello')  \n  "
        cleaned = CodeValidator.clean_code(code)
        assert cleaned.startswith("print")

    def test_normalizes_line_endings(self):
        code = "line1\r\nline2\r\nline3"
        cleaned = CodeValidator.clean_code(code)
        assert "\r\n" not in cleaned

    def test_removes_comment_lines(self):
        code = "# This is a comment\nprint('hello')\n# Another comment"
        cleaned = CodeValidator.clean_code(code)
        assert "# This is a comment" not in cleaned
        assert "print('hello')" in cleaned

    def test_preserves_import_comments(self):
        code = "# import pandas as pd\nprint('hello')"
        cleaned = CodeValidator.clean_code(code)
        assert "# import pandas" in cleaned


class TestConvenienceFunctions:
    def test_validate_code_function(self):
        result = validate_code("print(1)")
        assert result["valid"] is True
        assert result["safe"] is True

    def test_is_safe_code_true(self):
        assert is_safe_code("print(1)") is True

    def test_is_safe_code_false_syntax(self):
        assert is_safe_code("def foo(:") is False

    def test_is_safe_code_false_unsafe(self):
        assert is_safe_code("import os") is False
