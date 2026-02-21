"""
Environment Configuration Manager
Manages .env file and environment variables.
"""

import os
from pathlib import Path
from typing import Dict, Optional

class EnvManager:
    def __init__(self):
        self.env_path = Path(__file__).parent.parent.parent / ".env"
        self._ensure_env_file()
    
    def _ensure_env_file(self):
        """Ensure .env file exists."""
        if not self.env_path.exists():
            self.env_path.write_text("", encoding='utf-8')
    
    def get_all_vars(self) -> Dict[str, str]:
        """Get all environment variables from .env file."""
        env_vars = {}
        
        if not self.env_path.exists():
            return env_vars
        
        with open(self.env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                
                # Skip comments and empty lines
                if not line or line.startswith('#'):
                    continue
                
                # Parse KEY=VALUE
                if '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # Remove quotes if present
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    elif value.startswith("'") and value.endswith("'"):
                        value = value[1:-1]
                    
                    env_vars[key] = value
        
        return env_vars
    
    def get_var(self, key: str) -> Optional[str]:
        """Get a specific environment variable."""
        return self.get_all_vars().get(key)
    
    def set_var(self, key: str, value: str):
        """Set or update an environment variable."""
        env_vars = self.get_all_vars()
        env_vars[key] = value
        self._write_env_file(env_vars)
    
    def delete_var(self, key: str):
        """Delete an environment variable."""
        env_vars = self.get_all_vars()
        if key in env_vars:
            del env_vars[key]
            self._write_env_file(env_vars)
    
    def update_all_vars(self, env_vars: Dict[str, str]):
        """Update all environment variables."""
        self._write_env_file(env_vars)
    
    def _write_env_file(self, env_vars: Dict[str, str]):
        """Write environment variables to .env file."""
        lines = []
        
        # Add header comment
        lines.append("# AICortex V4 Environment Configuration")
        lines.append("# Auto-managed by Sovereign Chat Extension")
        lines.append("")
        
        # Write key-value pairs
        for key, value in sorted(env_vars.items()):
            # Escape values with spaces or special characters
            if ' ' in value or any(c in value for c in ['"', "'", '#', '$']):
                value = f'"{value}"'
            lines.append(f"{key}={value}")
        
        self.env_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    
    def get_common_vars(self) -> Dict[str, str]:
        """Get common environment variables with defaults."""
        current_vars = self.get_all_vars()
        
        common = {
            "CORTEX_HOME": os.getenv("CORTEX_HOME", str(Path.home() / ".cortex")),
            "KERNEL_PORT": "8888",
            "KERNEL_HOST": "localhost",
            "BASE_URL": "http://localhost:8888",
            "OPENROUTER_API_KEY": "",
            "ANTHROPIC_API_KEY": "",
            "OPENAI_API_KEY": "",
            "GEMINI_API_KEY": "",
            "LOG_LEVEL": "INFO",
            "ENABLE_TELEMETRY": "false",
            "MAX_THREADS": "4",
            "CACHE_DIR": ".cache"
        }
        
        # Override with actual values from .env
        for key in common.keys():
            if key in current_vars:
                common[key] = current_vars[key]
        
        # Add any extra vars not in common list
        for key, value in current_vars.items():
            if key not in common:
                common[key] = value
        
        return common

# Singleton instance
_env_manager = None

def get_env_manager() -> EnvManager:
    """Get singleton EnvManager instance."""
    global _env_manager
    if _env_manager is None:
        _env_manager = EnvManager()
    return _env_manager
