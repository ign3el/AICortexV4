"""
Agentic Cortex - Chronicle Agent
Specialized documentation agent for summarizing successful missions.
Inherits from DocumentationAgent for core logic.
"""

from .documentation import DocumentationAgent
from typing import Dict, List, Any

class ChronicleAgent(DocumentationAgent):
    """
    Chronicle agent - responsible for creating the 'Living Wiki' entries.
    Auto-triggered after successful agent executions.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "CHRONICLER"
        # Expertise loaded from protocols/chronicle.md
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute Chronicle task AND persist the result to the Living Wiki.
        """
        # 1. Run standard generation via AI (inherited logic)
        result = await super().execute(task, tools, context)
        
        if result.get("status") == "success":
            try:
                # 2. Extract documentation content
                analysis = result.get("data", {}).get("analysis", "")
                if not analysis:
                    return result

                # 3. Generate a safe filename based on task or timestamp
                import time
                import re
                mission_name = context.get("original_task", "mission")
                safe_name = re.sub(r'[^a-zA-Z0-9]', '_', str(mission_name)[:30]).lower()
                filename = f"mission_{safe_name}_{int(time.time())}.md"
                
                # 4. Save to Knowledge Base (Living Wiki)
                if self.memory and hasattr(self.memory, 'kb'):
                    self.memory.kb.add_document(
                        filename=filename,
                        content=str(analysis),
                        metadata={
                            "agent": self.name,
                            "type": "mission_brief",
                            "timestamp": time.time()
                        }
                    )
                    self.log(f"📖 WIKI: Mission brief persisted to {filename}")
                    result["message"] += f" (Persisted to Wiki: {filename})"
                
            except Exception as e:
                self.log(f"WIKI PERSISTENCE FAILED: {e}", "ERROR")
        
        return result
