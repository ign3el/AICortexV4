"""
Agentic Cortex - Debug Agent
Migrated from V2.1 PowerShell implementation

SME Expertise: Bug analysis, root cause identification, debugging strategies
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any

class DebugAgent(BaseAgent):
    """
    The Debug agent analyzes bugs and provides fix recommendations.
    It CANNOT write code directly - it must route to Coder for implementation.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "ANALYST"
        # Expertise is now loaded dynamically by BaseAgent from protocols/debug.md
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute debug analysis (Force Production AI)."""
        self.log(f"Analyzing bug: {task}")
        self.log("Executing in PRODUCTION mode (AI-powered)")
            
        # Beta Phase: AI Execution
        self.log("Executing in BETA mode (AI-powered)")
        try:
            if not self.ai_server:
                 return {"status": "failure", "message": "AI Server not available"}
            
            code_content = self._read_file_from_context(context)
            if not code_content:
                 self.log("No code content provided - proceeding with task-only analysis")
                 code_content = "No code context provided."
            
            # 1. Intent Check
            
            # 2. Consult AI
            result = await self.ai_server.consult_sme(
                self.name, task, code_content, self.sme_expertise, context
            )
            
            if not result["success"]:
                 return {"status": "failure", "message": result.get("error"), "errors": [result.get("error")]}
            
            # 3. Format Output
            analysis_data = result["analysis"]
            api_requests = result.get("api_requests", 0)
            
            pipeline_result = {
                "agent": self.name,
                "findings": analysis_data.get("findings", []),
                "approval": analysis_data.get("approval", False),
                "justification": analysis_data.get("justification", "No justification provided"),
                "api_requests": api_requests,
                "tokens_used": result.get("response_tokens", 0),
                "model_used": result.get("model", "Gemini 3 Pro")
            }
            
            # 4. Return Output (Stateless)
            return {
                "status": "success",
                "message": "Debug Analysis Complete",
                "data": pipeline_result,
                "model_name": result.get("model", "Gemini 3 Pro")
            }
        except Exception as e:
            self.log(f"Debug fatal error: {str(e)}", level="ERROR")
            raise Exception(f"Debug Agent execution blocked: {str(e)}")
