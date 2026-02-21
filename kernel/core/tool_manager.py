"""
Tool Permission Manager
Manages which tools are available for each execution mode.
"""

import json
from pathlib import Path
from typing import List, Dict, Any
from kernel.core.mode_manager import ExecutionMode

class ToolPermissionManager:
    def __init__(self):
        self.config_path = Path(__file__).parent.parent / "config" / "tool_permissions.json"
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load tool permissions from config file."""
        if not self.config_path.exists():
            return {"modes": {}, "tools": {}}
        
        with open(self.config_path, 'r') as f:
            return json.load(f)
    
    def save_config(self):
        """Save current config to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(self._config, f, indent=2)
    
    def reload_config(self):
        """Reload configuration from file."""
        self._config = self._load_config()
    
    def get_allowed_tools(self, mode: ExecutionMode) -> List[str]:
        """Get list of tools allowed for a specific mode."""
        mode_config = self._config.get("modes", {}).get(mode.value, {})
        return mode_config.get("allowed_tools", [])
    
    def is_tool_allowed(self, tool_name: str, mode: ExecutionMode) -> bool:
        """Check if a tool is allowed in the current mode."""
        allowed = self.get_allowed_tools(mode)
        return tool_name in allowed
    
    def get_all_tools(self) -> Dict[str, Any]:
        """Get all available tools with metadata."""
        return self._config.get("tools", {})
    
    def get_modes_config(self) -> Dict[str, Any]:
        """Get all mode configurations."""
        return self._config.get("modes", {})
    
    def update_mode_tools(self, mode: str, tools: List[str]):
        """Update allowed tools for a specific mode."""
        if "modes" not in self._config:
            self._config["modes"] = {}
        
        if mode not in self._config["modes"]:
            self._config["modes"][mode] = {"allowed_tools": []}
        
        self._config["modes"][mode]["allowed_tools"] = tools
        self.save_config()

# Singleton instance
_tool_manager = None

def get_tool_manager() -> ToolPermissionManager:
    """Get singleton ToolPermissionManager instance."""
    global _tool_manager
    if _tool_manager is None:
        _tool_manager = ToolPermissionManager()
    return _tool_manager
