"""
MCP Configuration Manager
Manages Model Context Protocol server configurations.
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional

class MCPConfigManager:
    def __init__(self):
        self.config_path = Path(__file__).parent.parent / "config" / "mcp_servers.json"
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load MCP server configurations."""
        if not self.config_path.exists():
            return {
                "mcpServers": {
                    "example-server": {
                        "command": "node",
                        "args": ["path/to/server.js"],
                        "env": {},
                        "disabled": False
                    }
                }
            }
        
        with open(self.config_path, 'r') as f:
            return json.load(f)
    
    def save_config(self):
        """Save MCP configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(self._config, f, indent=2)
    
    def get_all_servers(self) -> Dict[str, Any]:
        """Get all MCP server configurations."""
        return self._config.get("mcpServers", {})
    
    def add_server(self, name: str, command: str, args: List[str], env: Optional[Dict[str, str]] = None):
        """Add a new MCP server configuration."""
        if "mcpServers" not in self._config:
            self._config["mcpServers"] = {}
        
        self._config["mcpServers"][name] = {
            "command": command,
            "args": args,
            "env": env or {},
            "disabled": False
        }
        self.save_config()
    
    def remove_server(self, name: str):
        """Remove an MCP server configuration."""
        if "mcpServers" in self._config and name in self._config["mcpServers"]:
            del self._config["mcpServers"][name]
            self.save_config()
    
    def toggle_server(self, name: str, enabled: bool):
        """Enable or disable an MCP server."""
        if "mcpServers" in self._config and name in self._config["mcpServers"]:
            self._config["mcpServers"][name]["disabled"] = not enabled
            self.save_config()
    
    def update_servers(self, servers: Dict[str, Any]):
        """Update all MCP server configurations."""
        self._config["mcpServers"] = servers
        self.save_config()

# Singleton instance
_mcp_config_manager = None

def get_mcp_config_manager() -> MCPConfigManager:
    """Get singleton MCPConfigManager instance."""
    global _mcp_config_manager
    if _mcp_config_manager is None:
        _mcp_config_manager = MCPConfigManager()
    return _mcp_config_manager
