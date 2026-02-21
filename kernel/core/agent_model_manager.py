"""
Agent Model Configuration Manager
Manages which models each agent uses.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional

class AgentModelManager:
    def __init__(self):
        self.config_path = Path(__file__).parent.parent / "config" / "agent_models.json"
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load agent model configurations."""
        if not self.config_path.exists():
            return self._get_default_config()
        
        with open(self.config_path, 'r') as f:
            return json.load(f)
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default agent model configuration."""
        return {
            "agents": {
                "Executive": {
                    "category": "default",
                    "model_override": None,
                    "description": "Default orchestrator agent"
                },
                "Coder": {
                    "category": "coding",
                    "model_override": None,
                    "description": "Code implementation specialist"
                },
                "Architect": {
                    "category": "default",
                    "model_override": None,
                    "description": "System design specialist"
                },
                "Analyst": {
                    "category": "default",
                    "model_override": None,
                    "description": "Data analysis specialist"
                },
                "Reviewer": {
                    "category": "default",
                    "model_override": None,
                    "description": "Code review specialist"
                },
                "Security": {
                    "category": "security",
                    "model_override": None,
                    "description": "Security analysis specialist"
                }
            }
        }
    
    def save_config(self):
        """Save agent model configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(self._config, f, indent=2)
    
    def get_all_agents(self) -> Dict[str, Any]:
        """Get all agent configurations."""
        return self._config.get("agents", {})
    
    def get_agent_config(self, agent_name: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific agent."""
        return self._config.get("agents", {}).get(agent_name)
    
    def update_agent_model(self, agent_name: str, category: Optional[str] = None, model_override: Optional[str] = None):
        """Update model configuration for an agent."""
        if "agents" not in self._config:
            self._config["agents"] = {}
        
        if agent_name not in self._config["agents"]:
            self._config["agents"][agent_name] = {
                "description": f"{agent_name} agent"
            }
        
        if category is not None:
            self._config["agents"][agent_name]["category"] = category
        
        if model_override is not None:
            self._config["agents"][agent_name]["model_override"] = model_override if model_override else None
        
        self.save_config()
    
    def update_all_agents(self, agents: Dict[str, Any]):
        """Update all agent configurations."""
        self._config["agents"] = agents
        self.save_config()

# Singleton instance
_agent_model_manager = None

def get_agent_model_manager() -> AgentModelManager:
    """Get singleton AgentModelManager instance."""
    global _agent_model_manager
    if _agent_model_manager is None:
        _agent_model_manager = AgentModelManager()
    return _agent_model_manager
