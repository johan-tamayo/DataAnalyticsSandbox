"""Code validation utilities for generated Python code"""

import ast
import re
from typing import List, Dict, Any, Tuple

from app.utils.exceptions import ValidationException
from app.utils.logger import get_logger

logger = get_logger(__name__)


class CodeValidator:
    """Validator for generated Python code"""

    DANGEROUS_IMPORTS = {
        "os",
        "sys",
        "subprocess",
        "shutil",
        "socket",
        "urllib",
        "requests",
        "http",
        "ftplib",
        "smtplib",
        "telnetlib",
        "pickle",
        "shelve",
        "eval",
        "exec",
        "__import__",
    }

    DANGEROUS_BUILTINS = {
        "eval",
        "exec",
        "compile",
        "__import__",
        "open",
        "input",
        "breakpoint",
    }

    ALLOWED_IMPORTS = {
        "pandas",
        "numpy",
        "matplotlib",
        "seaborn",
        "plotly",
        "scipy",
        "sklearn",
        "statsmodels",
        "math",
        "statistics",
        "datetime",
        "json",
        "csv",
        "re",
        "collections",
        "itertools",
        "functools",
    }

    @staticmethod
    def parse_code(code: str) -> ast.AST:
        """
        Parse Python code into AST
        
        Args:
            code: Python code string
            
        Returns:
            AST tree
            
        Raises:
            ValidationException: If code cannot be parsed
        """
        try:
            return ast.parse(code)
        except SyntaxError as e:
            logger.error(f"Syntax error in code: {str(e)}")
            raise ValidationException(
                f"Invalid Python syntax: {str(e)}",
                details={
                    "error": str(e),
                    "line": e.lineno,
                    "offset": e.offset,
                }
            )

    @staticmethod
    def extract_imports(tree: ast.AST) -> List[str]:
        """
        Extract all imports from AST
        
        Args:
            tree: AST tree
            
        Returns:
            List of imported module names
        """
        imports = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.append(node.module.split(".")[0])
        
        return imports

    @staticmethod
    def check_dangerous_imports(imports: List[str]) -> List[str]:
        """
        Check for dangerous imports
        
        Args:
            imports: List of imported module names
            
        Returns:
            List of dangerous imports found
        """
        dangerous = []
        
        for imp in imports:
            if imp in CodeValidator.DANGEROUS_IMPORTS:
                dangerous.append(imp)
        
        return dangerous

    @staticmethod
    def check_dangerous_builtins(tree: ast.AST) -> List[str]:
        """
        Check for dangerous builtin functions
        
        Args:
            tree: AST tree
            
        Returns:
            List of dangerous builtins found
        """
        dangerous = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                if node.id in CodeValidator.DANGEROUS_BUILTINS:
                    dangerous.append(node.id)
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in CodeValidator.DANGEROUS_BUILTINS:
                        dangerous.append(node.func.id)
        
        return list(set(dangerous))

    @staticmethod
    def check_file_operations(tree: ast.AST) -> bool:
        """
        Check if code contains file operations
        
        Args:
            tree: AST tree
            
        Returns:
            True if file operations found
        """
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id == "open":
                        return True
        
        return False

    @staticmethod
    def validate_syntax(code: str) -> Tuple[bool, str | None]:
        """
        Validate code syntax
        
        Args:
            code: Python code string
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            ast.parse(code)
            return True, None
        except SyntaxError as e:
            return False, f"Syntax error at line {e.lineno}: {str(e)}"

    @staticmethod
    def validate_safety(code: str, strict: bool = False) -> Tuple[bool, List[str]]:
        """
        Validate code safety
        
        Args:
            code: Python code string
            strict: If True, only allow whitelisted imports
            
        Returns:
            Tuple of (is_safe, list of warnings)
        """
        try:
            tree = CodeValidator.parse_code(code)
        except ValidationException:
            return False, ["Code contains syntax errors"]
        
        warnings = []
        
        imports = CodeValidator.extract_imports(tree)
        dangerous_imports = CodeValidator.check_dangerous_imports(imports)
        
        if dangerous_imports:
            warnings.append(f"Dangerous imports detected: {', '.join(dangerous_imports)}")
        
        if strict:
            disallowed = [imp for imp in imports if imp not in CodeValidator.ALLOWED_IMPORTS]
            if disallowed:
                warnings.append(f"Disallowed imports: {', '.join(disallowed)}")
        
        dangerous_builtins = CodeValidator.check_dangerous_builtins(tree)
        if dangerous_builtins:
            warnings.append(f"Dangerous builtins detected: {', '.join(dangerous_builtins)}")
        
        has_file_ops = CodeValidator.check_file_operations(tree)
        if has_file_ops:
            warnings.append("File operations detected")
        
        is_safe = len(warnings) == 0
        return is_safe, warnings

    @staticmethod
    def validate_code(code: str, strict: bool = False) -> Dict[str, Any]:
        """
        Comprehensive code validation
        
        Args:
            code: Python code string
            strict: If True, apply strict validation
            
        Returns:
            Validation result dictionary
        """
        result = {
            "valid": True,
            "safe": True,
            "warnings": [],
            "errors": [],
        }
        
        syntax_valid, syntax_error = CodeValidator.validate_syntax(code)
        if not syntax_valid:
            result["valid"] = False
            result["errors"].append(syntax_error)
            return result
        
        is_safe, warnings = CodeValidator.validate_safety(code, strict=strict)
        result["safe"] = is_safe
        result["warnings"] = warnings
        
        if not is_safe:
            logger.warning(f"Code validation warnings: {warnings}")
        
        return result

    @staticmethod
    def extract_code_blocks(text: str) -> List[str]:
        """
        Extract code blocks from markdown-formatted text
        
        Args:
            text: Text containing code blocks
            
        Returns:
            List of extracted code blocks
        """
        pattern = r"```(?:python)?\n(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)
        return matches

    @staticmethod
    def clean_code(code: str) -> str:
        """
        Clean and normalize code
        
        Args:
            code: Python code string
            
        Returns:
            Cleaned code
        """
        code = code.strip()
        
        code = re.sub(r'\r\n', '\n', code)
        
        lines = code.split('\n')
        cleaned_lines = []
        for line in lines:
            if not line.strip().startswith('#'):
                cleaned_lines.append(line)
            elif 'import' in line or 'from' in line:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)


def validate_code(code: str, strict: bool = False) -> Dict[str, Any]:
    """
    Convenience function to validate code
    
    Args:
        code: Python code string
        strict: If True, apply strict validation
        
    Returns:
        Validation result dictionary
    """
    return CodeValidator.validate_code(code, strict=strict)


def is_safe_code(code: str) -> bool:
    """
    Convenience function to check if code is safe
    
    Args:
        code: Python code string
        
    Returns:
        True if code is safe
    """
    result = validate_code(code)
    return result["valid"] and result["safe"]
