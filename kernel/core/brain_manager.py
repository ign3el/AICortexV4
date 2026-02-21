"""
Brain Content Manager
Manages protocols, skills, standards, and workflows in the brain/ directory.
"""

import os
from pathlib import Path
from typing import Dict, List, Optional

class BrainManager:
    def __init__(self):
        self.brain_path = Path(__file__).parent.parent.parent / "brain"
        self.protocols_path = self.brain_path / "protocols"
        self.skills_path = self.brain_path / "skills"
        self.standards_path = self.brain_path / "standards"
        self.workflows_path = self.brain_path / "workflows"
    
    def _ensure_directories(self):
        """Ensure all brain directories exist."""
        for path in [self.protocols_path, self.skills_path, self.standards_path, self.workflows_path]:
            path.mkdir(parents=True, exist_ok=True)
    
    def list_files(self, category: str) -> List[Dict[str, str]]:
        """List all files in a category."""
        category_map = {
            "protocols": self.protocols_path,
            "skills": self.skills_path,
            "standards": self.standards_path,
            "workflows": self.workflows_path
        }
        
        path = category_map.get(category)
        if not path or not path.exists():
            return []
        
        files = []
        for file in path.glob("*.md"):
            files.append({
                "name": file.name,
                "path": str(file),
                "size": file.stat().st_size
            })
        
        return sorted(files, key=lambda x: x["name"])
    
    def read_file(self, category: str, filename: str) -> Optional[str]:
        """Read content of a specific file."""
        category_map = {
            "protocols": self.protocols_path,
            "skills": self.skills_path,
            "standards": self.standards_path,
            "workflows": self.workflows_path
        }
        
        path = category_map.get(category)
        if not path:
            return None
        
        file_path = path / filename
        if not file_path.exists():
            return None
        
        return file_path.read_text(encoding='utf-8')
    
    def write_file(self, category: str, filename: str, content: str):
        """Write content to a file."""
        category_map = {
            "protocols": self.protocols_path,
            "skills": self.skills_path,
            "standards": self.standards_path,
            "workflows": self.workflows_path
        }
        
        path = category_map.get(category)
        if not path:
            raise ValueError(f"Invalid category: {category}")
        
        self._ensure_directories()
        file_path = path / filename
        file_path.write_text(content, encoding='utf-8')
    
    def delete_file(self, category: str, filename: str):
        """Delete a file."""
        category_map = {
            "protocols": self.protocols_path,
            "skills": self.skills_path,
            "standards": self.standards_path,
            "workflows": self.workflows_path
        }
        
        path = category_map.get(category)
        if not path:
            raise ValueError(f"Invalid category: {category}")
        
        file_path = path / filename
        if file_path.exists():
            file_path.unlink()

# Singleton instance
_brain_manager = None

def get_brain_manager() -> BrainManager:
    """Get singleton BrainManager instance."""
    global _brain_manager
    if _brain_manager is None:
        _brain_manager = BrainManager()
    return _brain_manager
