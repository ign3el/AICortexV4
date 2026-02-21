"""
Agentic Cortex - Analytics Agent
Migrated from V2.1 PowerShell implementation

SME Expertise: Data analysis, metrics collection, reporting
"""

from agents.base_agent import BaseAgent
from typing import Dict, List, Any

class AnalyticsAgent(BaseAgent):
    """
    The Analytics agent - ANALYST.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        
        self.role = "ANALYST"
        # Expertise is now loaded dynamically by BaseAgent from protocols/analytics.md
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Analytics agent task."""
        self.log(f"Received task: {task}")
        
        # Standardize file reading
        code_content = self._read_file_from_context(context)
        if code_content:
            self.log(f"Read {len(code_content)} chars for analysis")

        # Real Implementation (Beta/Prod)
        # V5.6 FIX: Validate AI server is initialized
        if not self.ai_server:
            error_msg = f"AI Server not initialized for {self.name}. Mode: {self.mode}"
            self.log(error_msg, level="ERROR")
            import logging
            logger = logging.getLogger("AgenticCortex.Agent")
            logger.error(f"[{self.name}] {error_msg}")
            return {"status": "failure", "message": error_msg, "error_type": "AIServerNotInitialized"}
        
        try:
             if code_content:
                 result = await self.ai_server.consult_sme(
                    self.name, task, code_content, self.sme_expertise, context
                )
             else:
                 result = await self.ai_server.consult_general(
                    self.name, task, self.sme_expertise, context
                )
             
             if not result["success"]:
                 return {"status": "failure", "message": result.get("error"), "errors": [result.get("error")]}

             # Format Output
             analysis_data = result["analysis"]
             api_requests = result.get("api_requests", 0)
             
             # V4.2 Unified Flattening
             findings = analysis_data.get("findings", [])
             justification = analysis_data.get("justification", "")
             analysis_text = analysis_data.get("analysis") if isinstance(analysis_data, dict) else str(analysis_data)

             pipeline_result = {
                 "agent": self.name,
                 "analysis": analysis_text,
                 "findings": findings,
                 "justification": justification,
                 "api_requests": api_requests,
                 "tokens_used": result.get("response_tokens", 0),
                 "model_used": result.get("model", "Gemini 3 Pro"),
                 "verdict": "APPROVE" if analysis_data.get("approval", False) else "REVIEW"
             }
             
             self.log(f"Task completed. Tokens: {pipeline_result['tokens_used']}")
             
             return {
                 "status": "success",
                 "message": f"{self.name} agent processed: {task}",
                 "data": pipeline_result,
                 "model_name": result.get("model", "Gemini 3 Pro")
             }
        except Exception as e:
         self.log(f"Fatal error: {e}", level="ERROR")
         import traceback
         import logging
         logger = logging.getLogger("AgenticCortex.Agent")
         logger.error(f"[{self.name}] Execute failed with exception: {e}", exc_info=True)
         logger.error(f"[{self.name}] Stack trace: {traceback.format_exc()}")
         return {"status": "failure", "message": str(e), "error_type": type(e).__name__}
