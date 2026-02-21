"""
Reviewer Agent - Hostile Auditor
Part of the Mandatory Quality Pipeline.
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any
import os
import sys

# Add registry to path
from models import QualityReview

class ReviewerAgent(BaseAgent):
    """
    Hostile Auditor.
    finds bugs, doesn't fix them.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "HOSTILE_AUDITOR"
        # Expertise is now loaded dynamically by BaseAgent from protocols/reviewer.md

    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        self.publish_event("AGENT_ACTIVATED")
        self.log(f"Starting Hostile Review for: {task}")
        
        # V5.0 Fix: Ensure we check both context and internal bus piping
        code_to_review = self._read_file_from_context(context)
        
        if not code_to_review:
            # V2 Smart Lookup: Check if we have a coder output in the bus history
            # This is a common pattern where the context contains the entire bus snapshot
            workflow_bus = context.get("workflow_bus_snapshot", {})
            for step_id, step_data in workflow_bus.items():
                if isinstance(step_data, dict) and "generated_code" in step_data:
                    self.log(f"Recovered code from step '{step_id}'")
                    code_to_review = step_data["generated_code"]
                    break
        
        if not code_to_review:
            # V4.2 Fallback: Identity Check
            result = await self.ai_server.consult_sme(
                self.name, task, "No code context", self.sme_expertise, context
            )
            if result["success"]:
                 return {
                     "status": "success",
                     "message": f"Reviewer Ready: {str(result['analysis'])[:50]}...",
                     "data": {
                         "analysis": result["analysis"], 
                         "verdict": "READY",
                         "model_used": result.get("model", "Unknown"),
                         "model_name": result.get("model", "Unknown")
                     },
                     "metadata": result.get("metadata", {}) # V4.5 Trace Transparency
                 }

            # Plan Publish with Failure
            self.publish_event("AGENT_PLAN_PUBLISHED", {"plan": "Audit aborted: No code source found."})
            return {
                "status": "failure",
                "message": "No code provided for review",
                "errors": ["Missing 'code_content' or valid file path in context"]
            }

        self.publish_event("AGENT_PLAN_PUBLISHED", {"plan": "Performing Hostile Audit for pattern violations and edge cases."})
        self.publish_event("TODO_CREATED", {"todo_id": "reviewer_audit", "todo_text": "Code Audit & Edge Case Analysis"})
        self.publish_event("TODO_UPDATED", {"todo_id": "reviewer_audit", "status": "in_progress"})

        if self.mode == "alpha":
            result = self._execute_alpha()
        else:
            result = await self._execute_beta(task, code_to_review, context)
            
        if result["status"] == "success":
            self.publish_event("TODO_UPDATED", {"todo_id": "reviewer_audit", "status": "completed"})
        else:
            self.publish_event("TODO_UPDATED", {"todo_id": "reviewer_audit", "status": "failed", "error": result.get("message")})
            
        return result

    def _execute_alpha(self):
        return {
            "status": "success",
            "message": "Alpha Stub Review: Approved",
            "data": {"approval": True, "justification": "Alpha Mode Scan"}
        }

    async def _execute_beta(self, task: str, code: str, context: Dict[str, Any]):
        # Retrieve Memory
        agent_history = ""
        if self.memory:
             try:
                 agent_history = self.memory.format_history_for_ai(self.name, limit=20)
             except Exception as e:
                 self.log(f"Memory read failed: {e}", "WARN")

        result = await self.ai_server.review_code(
            agent_name=self.name, 
            code=code, 
            task=task, 
            agent_expertise=self.sme_expertise, 
            agent_history=agent_history,
            context=context
        )
        
        if not result["success"]:
            return {
                "status": "failure",
                "message": result.get("error", "Review failed with critical system error. Please check diagnostics and system logs."),
                "errors": [result.get("error")],
                "data": {
                    "model_used": "System (Error Fallback)",
                    "verdict": "ERROR"
                },
                "model_name": "System (Error Fallback)"
            }
        
        review_data = result["review"]
        review_data["api_requests"] = result.get("api_requests", 0)
        review_data["model_used"] = result.get("model", "Unknown")
        review_data["model_name"] = result.get("model", "Unknown")
        review_data["tokens_used"] = result.get("prompt_tokens", 0) + result.get("response_tokens", 0)
        
        # --- DOUBLE LOOP LOGIC ---
        # Map findings to Verdict
        # In a real heavy_reasoning model, we'd ask the LLM to set this explicitly.
        # For now, we infer based on finding severity/category.
        
        critical_design_flaws = [f for f in review_data.get("findings", []) 
                               if f.get("category") == "SPEC" or "Architecture" in f.get("description", "")]
        
        blocking_bugs = [f for f in review_data.get("findings", []) 
                        if f.get("severity") in ["CRITICAL", "BLOCKING"]]
        
        if not review_data.get("approval"):
            if critical_design_flaws:
                review_data["verdict"] = "RETRY_ARCHITECT"
                self.log("⚠️ Verdict: RETRY_ARCHITECT (Design Flaw Detected)")
            elif blocking_bugs:
                # V4 Logic: If we have blocking bugs, try Remediator first if they are fixable
                # For now, let's treat all blocking bugs as NEEDS_REMEDIATION to exercise the path
                review_data["verdict"] = "NEEDS_REMEDIATION"
                self.log("⚠️ Verdict: NEEDS_REMEDIATION (Implementation Error)")
            else:
                review_data["verdict"] = "NEEDS_REMEDIATION" # Default to remediation
        else:
             review_data["verdict"] = "APPROVE"
             self.log("✅ Verdict: APPROVE")

        return {
            "status": "success",
            "message": "Review completed",
            "data": review_data,
            "metadata": result.get("metadata", {}) # V4.5 Trace Transparency
        }
