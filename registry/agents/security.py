"""
Agentic Cortex - Security Agent
Migrated from V2.1 PowerShell implementation

SME Expertise: Security scanning, vulnerability detection, compliance checks
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any

class SecurityAgent(BaseAgent):
    """
    The Security agent - AUDITOR.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "AUDITOR"
        # Expertise is now loaded dynamically by BaseAgent from protocols/security.md
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Security agent task (Force Production AI)."""
        self.publish_event("AGENT_ACTIVATED")
        self.log(f"Received task: {task}")
        
        try:
            if not self.ai_server:
                 return {"status": "failure", "message": "AI Server not available"}
            
            code_content = self._read_file_from_context(context)
            if not code_content:
                 # V4.2 Fallback: Identity Check
                 result = await self.ai_server.consult_sme(
                    self.name, task, "No code context", self.sme_expertise, context
                 )
                 if result["success"]:
                     return {
                         "status": "success",
                         "message": f"Security Identity Check: {str(result['analysis'])[:50]}...",
                         "data": {"analysis": result["analysis"], "verdict": "READY"},
                         "metadata": result.get("metadata", {}) # V4.5 Trace Transparency
                     }
                 
                 self.publish_event("AGENT_PLAN_PUBLISHED", {"plan": "Security scan skipped: No code to audit."})
                 return {"status": "skipped", "message": "No code to audit"}
            
            self.publish_event("AGENT_PLAN_PUBLISHED", {"plan": "Scanning for vulnerabilities and compliance violations."})
            self.publish_event("TODO_CREATED", {"todo_id": "security_audit", "todo_text": "Vulnerability Scan & Compliance Audit"})
            self.publish_event("TODO_UPDATED", {"todo_id": "security_audit", "status": "in_progress"})
            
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
                "model_name": result.get("model", "Unknown"),
                "tokens_used": result.get("prompt_tokens", 0) + result.get("response_tokens", 0),
                "metadata": result.get("metadata", {}) # V4.5 Trace Transparency
            }
            
            # 4. Return Output (Stateless)
            self.publish_event("TODO_UPDATED", {"todo_id": "security_audit", "status": "completed"})
            return {
                "status": "success",
                "message": "Security Audit Complete",
                "data": pipeline_result,
                "metadata": result.get("metadata", {}) # V4.5 Trace Transparency
            }
        except Exception as e:
            self.publish_event("TODO_UPDATED", {"todo_id": "security_audit", "status": "failed", "error": str(e)})
            self.log(f"Security fatal error: {str(e)}", level="ERROR")
            raise Exception(f"Security Agent execution blocked: {str(e)}")
