"""
Fixer Agent - Surgical Remediator
Part of the Mandatory Quality Pipeline.
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any
import os
import sys


class FixerAgent(BaseAgent):
    """
    Surgical Remediator.
    Fixes reported issues without side effects.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "SURGICAL_REMEDIATOR"

        # Expertise is now loaded dynamically by BaseAgent from protocols/fixer.md

    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        self.publish_event("AGENT_ACTIVATED")
        self.log(f"Starting Surgical Fix for: {task}")
        
        original_code = self._read_file_from_context(context)
        findings = context.get("review_findings", {})
        
        if not original_code or not findings:
             # V4.2 Fallback: If no code/findings, behave like a standard agent (Identity Check)
             result = await self.ai_server.consult_sme(
                self.name, task, "No code context", self.sme_expertise, context
             )
             if result["success"]:
                 self.log(f"DEBUG PROBE: File={__file__}, AnalysisType={type(result.get('analysis'))}")
                 return {
                     "status": "success",
                     "message": f"Fixer Identity Check: {str(result['analysis'])[:50]}...",
                     "data": {
                         "analysis": result["analysis"], 
                         "verdict": "READY",
                         "model_used": result.get("model", "Unknown"),
                         "model_name": result.get("model", "Unknown")
                     }
                 }
             
             self.publish_event("AGENT_PLAN_PUBLISHED", {"plan": "Remediation aborted: Missing code or findings."})
             return {
                "status": "failure", 
                "message": "Missing code or findings",
                "errors": ["Context requires 'code_content' or file path, and 'review_findings'"]
            }

        self.publish_event("AGENT_PLAN_PUBLISHED", {"plan": "Applying surgical fixes based on audit findings."})
        self.publish_event("TODO_CREATED", {"todo_id": "fixer_remediation", "todo_text": "Surgical Code Remediation"})
        self.publish_event("TODO_UPDATED", {"todo_id": "fixer_remediation", "status": "in_progress"})

        if self.mode == "alpha":
             return {"status": "success", "message": "Alpha Fix: No changes", "data": {"code": original_code}}
        
        result = await self.ai_server.fix_code(
            agent_name=self.name,
            original_code=original_code,
            review_findings=findings,
            agent_expertise=self.sme_expertise,
            context=context
        )
        
        if not result["success"]:
             return {
                "status": "failure",
                "message": result.get("error", "Fix failed"),
                "errors": [result.get("error")]
            }
            
        if result["success"]:
            self.publish_event("TODO_UPDATED", {"todo_id": "fixer_remediation", "status": "completed"})
        else:
            self.publish_event("TODO_UPDATED", {"todo_id": "fixer_remediation", "status": "failed", "error": result.get("error")})

        return {
            "status": "success", 
            "message": "Fixes applied", 
            "data": {
                "code": result["code"],
                "api_requests": result.get("api_requests", 0),
                "model_used": result.get("model", "Unknown"),
                "model_name": result.get("model", "Unknown")
            }
        }
