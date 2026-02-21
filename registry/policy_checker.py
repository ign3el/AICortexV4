"""
Agentic Cortex - Policy Checker
Pre-write validation for code safety and quality
"""

from typing import Dict, List, Any, Optional
import os
import re

class PolicyViolation:
    """Represents a policy violation."""
    def __init__(self, rule: str, severity: str, message: str, file: str = None, line: int = None):
        self.rule = rule
        self.severity = severity  # "error" | "warning" | "info"
        self.message = message
        self.file = file
        self.line = line
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "message": self.message,
            "file": self.file,
            "line": self.line
        }

class PolicyChecker:
    """
    Validates code changes against security and quality policies.
    Runs before any file write operations.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.violations: List[PolicyViolation] = []
    
    def check_file_write(self, file_path: str, content: str) -> List[PolicyViolation]:
        """
        Check if a file write operation is allowed.
        
        Args:
            file_path: Path to the file being written
            content: Content to be written
            
        Returns:
            List of policy violations (empty if all checks pass)
        """
        self.violations = []
        
        # Run all policy checks
        self._check_dangerous_patterns(file_path, content)
        self._check_file_size(file_path, content)
        self._check_file_extension(file_path)
        self._check_secrets(file_path, content)
        
        return self.violations
    
    def _check_dangerous_patterns(self, file_path: str, content: str):
        """Check for dangerous code patterns."""
        dangerous_patterns = [
            (r"eval\s*\(", "DANGEROUS_EVAL", "Use of eval() is prohibited"),
            (r"exec\s*\(", "DANGEROUS_EXEC", "Use of exec() is prohibited"),
            (r"__import__\s*\(", "DANGEROUS_IMPORT", "Dynamic imports should be reviewed"),
            (r"os\.system\s*\(", "SHELL_EXECUTION", "Direct shell execution detected"),
            (r"subprocess\.call\s*\(", "SUBPROCESS_CALL", "Subprocess execution should be sandboxed"),
        ]
        
        for pattern, rule, message in dangerous_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                line_num = content[:match.start()].count('\n') + 1
                self.violations.append(
                    PolicyViolation(rule, "error", message, file_path, line_num)
                )
    
    def _check_file_size(self, file_path: str, content: str):
        """Check if file size is within limits."""
        max_size = self.config.get("max_file_size_kb", 1024)  # 1MB default
        size_kb = len(content.encode('utf-8')) / 1024
        
        if size_kb > max_size:
            self.violations.append(
                PolicyViolation(
                    "FILE_SIZE_LIMIT",
                    "error",
                    f"File size ({size_kb:.1f}KB) exceeds limit ({max_size}KB)",
                    file_path
                )
            )
    
    def _check_file_extension(self, file_path: str):
        """Check if file extension is allowed."""
        # Per user instruction: Coder has permission to edit any file type.
        # Check disabled to allow all extensions.
        pass
    
    def _check_secrets(self, file_path: str, content: str):
        """Check for potential secrets in code."""
        secret_patterns = [
            (r"password\s*=\s*['\"][\w]{4,100}['\"]", "HARDCODED_PASSWORD"),
            (r"api[_-]?key\s*=\s*['\"][\w]{4,100}['\"]", "HARDCODED_API_KEY"),
            (r"secret\s*=\s*['\"][\w]{4,100}['\"]", "HARDCODED_SECRET"),
            (r"token\s*=\s*['\"][\w]{4,100}['\"]", "HARDCODED_TOKEN"),
        ]
        
        for pattern, rule in secret_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                self.violations.append(
                    PolicyViolation(
                        rule,
                        "error",
                        "Potential hardcoded secret detected",
                        file_path
                    )
                )
    
    def has_errors(self) -> bool:
        """Check if there are any error-level violations."""
        return any(v.severity == "error" for v in self.violations)
    
    def get_summary(self) -> Dict[str, int]:
        """Get violation summary by severity."""
        return {
            "errors": sum(1 for v in self.violations if v.severity == "error"),
            "warnings": sum(1 for v in self.violations if v.severity == "warning"),
            "info": sum(1 for v in self.violations if v.severity == "info")
        }
