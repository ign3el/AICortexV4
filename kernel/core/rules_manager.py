"""
Custom Rules Manager
Manages cortexrules.md files at global and project levels.
"""

import os
from pathlib import Path
from typing import Optional, Tuple

class RulesManager:
    def __init__(self):
        self.global_rules_path = self._get_global_rules_path()
    
    def _get_global_rules_path(self) -> Path:
        """Get path to global cortexrules.md file."""
        # Use CORTEX_CONFIG_DIR environment variable or default to user home
        config_dir = os.environ.get('CORTEX_CONFIG_DIR')
        if config_dir:
            return Path(config_dir) / "cortexrules.md"
        else:
            return Path.home() / ".cortex" / "cortexrules.md"
    
    def get_global_rules(self) -> Optional[str]:
        """Read global cortexrules.md content."""
        if self.global_rules_path.exists():
            return self.global_rules_path.read_text(encoding='utf-8')
        return None
    
    def set_global_rules(self, content: str) -> None:
        """Write global cortexrules.md content."""
        self.global_rules_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_rules_path.write_text(content, encoding='utf-8')
    
    def get_project_rules(self, workspace_path: Optional[str]) -> Optional[str]:
        """Read project-specific cortexrules.md from workspace root."""
        if not workspace_path:
            return None
        
        project_rules_path = Path(workspace_path) / "cortexrules.md"
        if project_rules_path.exists():
            return project_rules_path.read_text(encoding='utf-8')
        return None
    
    def set_project_rules(self, workspace_path: str, content: str) -> None:
        """Write project-specific cortexrules.md to workspace root."""
        project_rules_path = Path(workspace_path) / "cortexrules.md"
        project_rules_path.write_text(content, encoding='utf-8')
    
    def get_combined_rules(self, workspace_path: Optional[str] = None) -> Tuple[Optional[str], Optional[str], str]:
        """
        Get both global and project rules.
        Returns: (global_rules, project_rules, combined_text)
        """
        global_rules = self.get_global_rules()
        project_rules = self.get_project_rules(workspace_path)
        
        combined_parts = []
        
        if global_rules:
            combined_parts.append("# Global Rules (cortexrules.md)")
            combined_parts.append(global_rules.strip())
        
        if project_rules:
            combined_parts.append("\n# Project Rules (cortexrules.md)")
            combined_parts.append(project_rules.strip())
        
        combined = "\n\n".join(combined_parts) if combined_parts else ""
        
        return (global_rules, project_rules, combined)
    
    def get_rules_for_prompt(self, workspace_path: Optional[str] = None) -> str:
        """Get formatted rules text for system prompt injection."""
        _, _, combined = self.get_combined_rules(workspace_path)
        
        if combined:
            return f"\n\n## Custom Instructions\n{combined}\n"
        return ""

# Singleton instance
_rules_manager = None

def get_rules_manager() -> RulesManager:
    """Get singleton RulesManager instance."""
    global _rules_manager
    if _rules_manager is None:
        _rules_manager = RulesManager()
    return _rules_manager
