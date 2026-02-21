"""
Agentic Cortex - Risk Agent
Migrated from V2.1 PowerShell implementation

SME Expertise: Risk assessment, impact analysis, mitigation strategies
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any

class RiskAgent(BaseAgent):
    """
    The Risk agent - ANALYST.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        
        self.role = "ANALYST"
        # Expertise is now loaded dynamically by BaseAgent from protocols/risk.md
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Risk agent task."""
        self.log(f"Received task: {task}")
        
        # Standardize file reading
        code_content = self._read_file_from_context(context)
        if code_content:
            self.log(f"Read {len(code_content)} chars for risk assessment")
        # Real Implementation (Production)
        try:
             result = await self.ai_server.consult_sme(
                self.name, task, code_content, self.sme_expertise, context
            )
             
             if not result["success"]:
                 return {"status": "failure", "message": result.get("error"), "errors": [result.get("error")]}

             # Format Output
             analysis_data = result["analysis"]
             
             # Hardening: Handle raw text analysis (e.g. from Native Fallback)
             if isinstance(analysis_data, str):
                 self.log("Risk analysis returned as raw text - wrapping in structured object")
                 analysis_data = {
                     "findings": [],
                     "analysis": analysis_data,
                     "approval": True,
                     "risk_level": "UNKNOWN"
                 }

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
             return {"status": "failure", "message": str(e)}
