"""
System Prompt Manager
Manages customizable system prompts for each execution mode.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional
from kernel.core.mode_manager import ExecutionMode

class PromptManager:
    def __init__(self):
        self.config_path = Path(__file__).parent.parent / "config" / "system_prompts.json"
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load system prompt configurations."""
        if not self.config_path.exists():
            return self._get_default_prompts()
        
        with open(self.config_path, 'r') as f:
            return json.load(f)
    
    def _get_default_prompts(self) -> Dict[str, Any]:
        """Get default system prompts."""
        return {
            "PLAN": {
                "description": "You are in PLAN mode (read-only). You can chat normally and answer questions. "
                              "When the user requests code changes or file operations, wrap your planning in <think> tags and ask for approval ('Ship it?'). "
                              "You CANNOT write files or execute code until approved.",
                "custom": ""
            },
            "BUILD": {
                "description": "You are in BUILD mode (write-enabled). You can chat normally and have full authorization to execute code, write files, and use all available tools. "
                              "Wrap your reasoning in <think> tags. Verify correctness before making changes.",
                "custom": ""
            },
            "REVIEW": {
                "description": "You are in REVIEW mode (read-only). You can chat normally, read files, and review code. "
                              "Wrap analysis in <think> tags. You CANNOT write files or execute code.",
                "custom": ""
            }
        }
    
    def save_config(self):
        """Save prompt configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(self._config, f, indent=2)
    
    def get_mode_prompt(self, mode: str) -> Dict[str, str]:
        """Get prompt configuration for a specific mode."""
        return self._config.get(mode, self._get_default_prompts().get(mode, {}))
    
    def update_mode_prompt(self, mode: str, description: Optional[str] = None, custom: Optional[str] = None):
        """Update prompt for a specific mode."""
        if mode not in self._config:
            self._config[mode] = self._get_default_prompts().get(mode, {"description": "", "custom": ""})
        
        if description is not None:
            self._config[mode]["description"] = description
        
        if custom is not None:
            self._config[mode]["custom"] = custom
        
        self.save_config()
    
    def get_all_prompts(self) -> Dict[str, Any]:
        """Get all mode prompts."""
        return self._config
    
    def reset_to_defaults(self):
        """Reset all prompts to defaults."""
        self._config = self._get_default_prompts()
        self.save_config()

# Singleton instance
_prompt_manager = None

def get_prompt_manager() -> PromptManager:
    """Get singleton PromptManager instance."""
    global _prompt_manager
    if _prompt_manager is None:
        _prompt_manager = PromptManager()
    return _prompt_manager
