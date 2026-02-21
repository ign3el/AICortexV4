"""
Agentic Cortex - Tool Sandbox
Restricts and validates tool execution for safety
"""

from typing import Dict, List, Any, Optional
import subprocess
import os
import shlex

class ToolSandbox:
    """
    Sandboxes tool execution to prevent dangerous operations.
    All tool calls must go through this sandbox.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.allowed_commands = self.config.get("allowed_commands", [
            "git", "npm", "pip", "python", "node", "pytest", "jest"
        ])
        self.blocked_commands = self.config.get("blocked_commands", [
            "rm", "del", "format", "dd", "mkfs", "fdisk"
        ])
    
    def execute_command(self, command: str, cwd: str = None, timeout: int = 30) -> Dict[str, Any]:
        """
        Execute a command in a sandboxed environment.
        
        Args:
            command: Command to execute
            cwd: Working directory
            timeout: Execution timeout in seconds
            
        Returns:
            Dict with execution results
        """
        # Parse command
        try:
            parts = shlex.split(command)
        except ValueError as e:
            return {
                "success": False,
                "error": f"Invalid command syntax: {e}",
                "stdout": "",
                "stderr": ""
            }
        
        if not parts:
            return {
                "success": False,
                "error": "Empty command",
                "stdout": "",
                "stderr": ""
            }
        
        cmd_name = parts[0]
        
        # Check if command is blocked
        if cmd_name in self.blocked_commands:
            return {
                "success": False,
                "error": f"Command '{cmd_name}' is blocked by security policy",
                "stdout": "",
                "stderr": ""
            }
        
        # Check if command is allowed
        if cmd_name not in self.allowed_commands:
            return {
                "success": False,
                "error": f"Command '{cmd_name}' is not in allowed list",
                "stdout": "",
                "stderr": ""
            }
        
        # Execute with restrictions
        try:
            result = subprocess.run(
                parts,
                cwd=cwd,
                timeout=timeout,
                capture_output=True,
                text=True,
                shell=False  # CRITICAL: Never use shell=True
            )
            
            return {
                "success": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "error": None if result.returncode == 0 else f"Command failed with code {result.returncode}"
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"Command timed out after {timeout}s",
                "stdout": "",
                "stderr": ""
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Execution failed: {str(e)}",
                "stdout": "",
                "stderr": ""
            }
    
    def validate_file_path(self, file_path: str, base_dir: str) -> bool:
        """
        Validate that a file path is within allowed boundaries.
        Prevents directory traversal attacks.
        
        Args:
            file_path: Path to validate
            base_dir: Base directory that file must be within
            
        Returns:
            True if path is safe, False otherwise
        """
        # Resolve to absolute paths
        abs_file = os.path.abspath(file_path)
        abs_base = os.path.abspath(base_dir)
        
        # Check if file is within base directory
        return abs_file.startswith(abs_base)
    
    def check_tool_permission(self, agent_name: str, tool_name: str, allowed_tools: List[str]) -> bool:
        """
        Check if an agent is allowed to use a specific tool.
        
        Args:
            agent_name: Name of the agent
            tool_name: Name of the tool
            allowed_tools: List of tools the agent is allowed to use
            
        Returns:
            True if allowed, False otherwise
        """
        return tool_name in allowed_tools
