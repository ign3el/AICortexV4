"""
Agentic Cortex - Remediator Agent
Migrated from V2.1 PowerShell implementation

SME Expertise: Automated fixes, issue remediation
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any

class RemediatorAgent(BaseAgent):
    """
    The Remediator agent - EXECUTOR.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        
        self.role = "EXECUTOR"
        # Expertise is now loaded dynamically by BaseAgent from protocols/remediator.md
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Remediator agent task - analyze issues and create remediation instructions."""
        self.log(f"Received task: {task}")
        
        # Check if AI server is available
        if not self.ai_server:
            return {
                "status": "failure",
                "message": "AI Server not available. Please check your API key configuration.",
                "errors": ["AI Server initialization failed - missing or invalid API key"]
            }
        
        # Get code and review findings from context
        code_content = self._read_file_from_context(context)
        review_findings = context.get("review_findings", {})
        
        if not code_content or not review_findings:
            # V4.2 Fallback: Identity Check / General Task
            result = await self.ai_server.consult_sme(
                self.name, task, "No code context", self.sme_expertise, context
            )
            if result["success"]:
                 return {
                     "status": "success",
                     "message": f"Remediator Ready: {str(result['analysis'])[:50]}...",
                     "data": {"analysis": result["analysis"], "verdict": "READY"}
                 }

            return {
                "status": "failure",
                "message": "Missing code or review findings",
                "errors": ["Context requires 'code_content' and 'review_findings'"]
            }
        
        self.log(f"Analyzing {len(str(review_findings))} chars of findings for remediation")
        
        try:
            # Call AI server to analyze and create remediation instructions
            result = await self.ai_server.consult_sme(
                agent_name=self.name,
                task=f"Analyze the following code and review findings. Create detailed, surgical remediation instructions for the Coder agent. DO NOT write code yourself - only provide clear instructions on what changes are needed and why.",
                code=code_content,
                agent_expertise=self.sme_expertise,
                context={
                    **context,
                    "review_findings": review_findings,
                    "instruction": "You are a surgical analyst. Identify exactly what needs to be fixed and provide step-by-step instructions for the Coder agent. Be specific about line numbers, functions, and changes needed."
                }
            )
            
            if not result["success"]:
                return {
                    "status": "failure",
                    "message": result.get("error", "Remediation analysis failed"),
                    "errors": [result.get("error")]
                }
            
            # Extract remediation instructions from analysis
            analysis_data = result.get("analysis", {})
            
            # Format remediation instructions for Coder
            remediation_instructions = {
                "original_code": code_content,
                "findings": review_findings,
                "remediation_plan": analysis_data,
                "instructions_for_coder": "Apply the remediation plan to fix all identified issues"
            }
            
            return {
                "status": "success",
                "message": "Remediation analysis complete - sending instructions to Coder",
                "data": {
                    "agent": self.name,
                    "remediation_instructions": remediation_instructions,
                    "api_requests": result.get("api_requests", 1),
                    "tokens_used": result.get("response_tokens", 0),
                    "model_used": result.get("model", "Unknown Model")
                }
            }
        
        except Exception as e:
            self.log(f"Remediator fatal error: {str(e)}", level="ERROR")
            return {
                "status": "failure",
                "message": f"Remediator execution blocked: {str(e)}",
                "errors": [str(e)]
            }
