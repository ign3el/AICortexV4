"""
Agentic Cortex - QA Agent
Migrated from V2.1 PowerShell implementation

SME Expertise: Test execution, quality assurance, test coverage analysis
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any

class QAAgent(BaseAgent):
    """
    The QA agent - VALIDATOR.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "VALIDATOR"
        # Expertise is now loaded dynamically by BaseAgent from protocols/qa.md
    
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute QA agent task (Force Production AI)."""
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
                         "message": f"QA Identity Check: {str(result['analysis'])[:50]}...",
                         "data": {"analysis": result["analysis"], "verdict": "READY"},
                         "metadata": result.get("metadata", {}) # V4.5 Trace Transparency
                     }
                 
                 self.publish_event("AGENT_PLAN_PUBLISHED", {"plan": "QA skipped: No code to validate."})
                 return {"status": "skipped", "message": "No code to validate"}
            
            self.publish_event("AGENT_PLAN_PUBLISHED", {"plan": "Executing validation suite and coverage analysis."})
            self.publish_event("TODO_CREATED", {"todo_id": "qa_validation", "todo_text": "Test Execution & Coverage Analysis"})
            self.publish_event("TODO_UPDATED", {"todo_id": "qa_validation", "status": "in_progress"})
            
            # 1.5 Skill-Gated Verification Logic
            extra_instructions = ""
            if any("react" in str(s).lower() for s in self.equipped_skills):
                extra_instructions = "\n[MANDATORY REACT CHECK]: Verify hook integrity and component atomicity."
            elif any("nodejs" in str(s).lower() for s in self.equipped_skills):
                extra_instructions = "\n[MANDATORY NODE CHECK]: Check for non-blocking I/O and memory safety."
            
            # 2. Consult AI
            result = await self.ai_server.consult_sme(
                self.name, task + extra_instructions, code_content, self.sme_expertise, context
            )
            
            if not result["success"]:
                 return {"status": "failure", "message": result.get("error"), "errors": [result.get("error")]}
            
            # 3. Format Output
            # AI now returns JSON with "findings" and "approval"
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
            self.publish_event("TODO_UPDATED", {"todo_id": "qa_validation", "status": "completed"})
            return {
                "status": "success",
                "message": "QA Analysis Complete",
                "data": pipeline_result,
                "metadata": result.get("metadata", {}) # V4.5 Trace Transparency
            }
        except Exception as e:
            self.publish_event("TODO_UPDATED", {"todo_id": "qa_validation", "status": "failed", "error": str(e)})
            self.log(f"QA fatal error: {str(e)}", level="ERROR")
            # Kernel-level blocking via Exception
            raise Exception(f"QA Agent execution blocked: {str(e)}")
