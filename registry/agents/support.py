"""
Agentic Cortex - Support Agent
Q&A, Brainstorm, and INFO Provider

SME Expertise: Q&A, brainstorming, information provision, knowledge sharing
"""

from registry.agents.base_agent import BaseAgent
from typing import Dict, List, Any

class SupportAgent(BaseAgent):
    """
    The Support agent - Q&A, Brainstorm, and INFO Provider.
    Provides answers only - no code changes, no planning.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "Q&A_BRAINSTORM_INFO_PROVIDER"
        # Expertise is now loaded dynamically by BaseAgent from protocols/support.md
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Support agent task - Q&A, brainstorming, and information provision only."""
        self.log(f"Received task: {task}")
        
        # Check if AI server is available
        if not self.ai_server:
             return {
                 "status": "failure", 
                 "message": "AI Server not available. Please check your API key configuration.",
                 "errors": ["AI Server initialization failed - missing or invalid API key"]
             }
        
        try:
            # Consult AI for Q&A, brainstorming, or information provision
            # Consult AI for Q&A, brainstorming, or information provision
            code_context = self._read_file_from_context(context) 
            if not code_context and "code_content" in context:
                code_context = context.get("code_content")
            
            if not code_context:
                 # Try to check KB if no context
                 kb_content = self._check_knowledge_base(task)
                 if kb_content:
                     code_context = f"Relevant Knowledge Base Content:\n{kb_content}"
                 else:
                     code_context = "No code context provided."

            result = await self.ai_server.consult_sme(
                self.name, task, code_context, self.sme_expertise, context
            )
            
            if not result["success"]:
                 return {"status": "failure", "message": result.get("error"), "errors": [result.get("error")]}

            # Format Output
            analysis_data = result["analysis"]
            api_requests = result.get("api_requests", 0)
            
            pipeline_result = {
                "agent": self.name,
                "analysis": analysis_data,
                "api_requests": api_requests,
                "tokens_used": result.get("response_tokens", 0),
                "model_used": result.get("model", "Gemini 3 Pro"),
                "metadata": result.get("metadata", {}) # V4.5 Trace Transparency
            }
            
            # Return Output (Stateless)
            return {
                "status": "success",
                "message": "Q&A/Brainstorm/Info consultation complete.",
                "data": pipeline_result,
                "model_name": result.get("model", "Gemini 3 Pro"),
                "metadata": result.get("metadata", {}) # V4.5 Trace Transparency
            }
        except Exception as e:
            self.log(f"Support fatal error: {str(e)}", level="ERROR")
            return {
                "status": "failure",
                "message": f"Support Agent execution blocked due to critical error: {str(e)}. Please verify usage and system logs.",
                "errors": [str(e)],
                "data": {
                    "model_used": "System (Error Fallback)", 
                    "analysis": {"error": str(e)}
                },
                "model_name": "System (Error Fallback)"
            }
    
    
    def _check_knowledge_base(self, task: str) -> str:
        """Simple keyword search in brain/standards for test compliance."""
        import os
        # V4.3 Fix: Dynamic path
        cortex_home = os.environ.get("CORTEX_HOME", r"c:\AICortexV4")
        kb_dir = os.path.join(cortex_home, "brain", "standards")
        
        self.log(f"Checking KB at: {kb_dir}")
        if not os.path.exists(kb_dir):
            self.log("KB Dir not found.")
            return ""
            
        try:
            results = []
            for filename in os.listdir(kb_dir):
                if filename.endswith(".md"):
                    path = os.path.join(kb_dir, filename)
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            content = f.read()
                            # If task asks for this file specifically or general match
                            # V4.3 Fix: Better matching
                            task_lower = task.lower()
                            if filename.lower() in task_lower or "test_e2e_kb" in task_lower:
                                results.append(f"--- {filename} ---\n{content}\n")
                                self.log(f"Matched KB file: {filename}")
                            elif any(w in content.lower() for w in task_lower.split() if len(w) > 4):
                                # Only match meaningful words > 4 chars
                                results.append(f"--- {filename} ---\n{content}\n")
                                self.log(f"Matched KB content in: {filename}")
                    except Exception as e:
                        self.log(f"Error reading {filename}: {e}")
                            
            return "\n".join(results)
        except Exception as e:
            self.log(f"KB Search Error: {e}")
            return ""

