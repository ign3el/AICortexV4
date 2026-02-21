"""
Agentic Cortex - SecurityBasic Agent
Migrated from V2.1 PowerShell implementation

SME Expertise: Basic security scans, common vulnerability checks
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any

class SecurityBasicAgent(BaseAgent):
    """
    The SecurityBasic agent - VALIDATOR.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        
        self.role = "VALIDATOR"
        # Expertise is now loaded dynamically by BaseAgent from protocols/securitybasic.md
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute SecurityBasic agent task."""
        self.log(f"Received task: {task}")
        
        # Standardize file reading
        code_content = self._read_file_from_context(context)
        if code_content:
            self.log(f"Read {len(code_content)} chars for basic security scan")
        # Real Implementation (Production)
        try:
             result = await self.ai_server.consult_sme(
                self.name, task, code_content, self.sme_expertise, context
            )
             
             if not result["success"]:
                 return {"status": "failure", "message": result.get("error"), "errors": [result.get("error")]}

             # Format Output
             analysis_data = result["analysis"]
             
             pipeline_result = {
                 "agent": self.name,
                 "analysis": analysis_data,
                 "tokens_used": result.get("response_tokens", 0),
                 "model_used": result.get("model", "Gemini 3 Pro"),
                 "api_requests": result.get("api_requests", 1),
                 "verdict": "COMPLETED"
             }
             
             self.log(f"Task completed. Tokens: {pipeline_result['tokens_used']}")
             
             return {
                 "status": "success",
                 "message": f"{self.name} agent processed task",
                 "data": pipeline_result,
                 "model_name": result.get("model", "Gemini 3 Pro")
             }
        except Exception as e:
             self.log(f"Fatal error: {e}", level="ERROR")
             return {
                 "status": "failure", 
                 "message": f"Security scan failed with critical error: {str(e)}. System logs contain full diagnostics and stack trace.",
                 "data": {
                     "model_used": "System (Error Fallback)",
                     "analysis": {"error": str(e)}
                 },
                 "model_name": "System (Error Fallback)"
             }
