"""
Agentic Cortex - Model-Agnostic AI MCP Server
Connects agents to the IDE's active AI model (Gemini, Sonnet, GPT, etc.)
No API keys or model IDs needed - uses whatever model is active in the IDE
"""

import os
import json
import subprocess
import tempfile
import asyncio
from typing import Dict, List, Any, Optional
# Robust Import Strategy for Model Router
import sys
# Force kernel path to be importable directly
kernel_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'kernel'))
if kernel_path not in sys.path:
    sys.path.append(kernel_path)

try:
    # Try direct import (preferred if kernel in path)
    from model_router import intelligent_router
except ImportError:
    try:
        # Try package import (if running from root)
        from kernel.model_router import intelligent_router
    except ImportError:
        # Re-raise with clear error
        raise ImportError("Could not import 'model_router' from kernel. Check sys.path.")

class AIMCPServer:
    """
    Model-agnostic MCP Server that connects to the IDE's active AI.
    Automatically uses whichever model is currently selected in the IDE.
    No API keys or hardcoded model IDs required.
    """
    
    def __init__(self):
        """
        Initialize AI MCP Server.
        No configuration needed - uses IDE's active model.
        """
        self.model_name = "ide-active-model"  # Will be updated from response
        # V5.6 Last Metadata tracking for Universal Forensics
        self.last_metadata = {}
    
    async def generate_code(self, 
                     agent_name: str,
                     task: str,
                     files: List[str],
                     agent_expertise: str,
                     agent_history: str,
                     context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate code using the IDE's active AI model.
        
        Args:
            agent_name: Name of the calling agent
            task: Task description
            files: List of files involved
            agent_expertise: Agent's SME expertise
            agent_history: Formatted agent history
            context: Additional context
            
        Returns:
            Dict with generated code and metadata
        """
        # Build comprehensive prompt
        prompt = self._build_code_generation_prompt(
            agent_name, task, files, agent_expertise, agent_history, context
        )
        
        # Extract Model Preference
        model_pref = context.get("model_preference", "auto")
        
        # --- KERNEL OVERRIDE (Forced Injection) ---
        if "injected_code" in context:
            return {
                "success": True,
                "code": context["injected_code"],
                "raw_response": "Kernel Override",
                "model": "manual-override",
                "prompt_tokens": 0,
                "response_tokens": len(context["injected_code"]),
                "api_requests": 0
            }
        
        try:
            # Call IDE's AI (model-agnostic)
            response = await self._call_ide_ai(agent_name, prompt, model_pref)
            
            if not response["success"]:
                return {
                    "success": False,
                    "error": response.get("error", "AI call failed"),
                    "code": None
                }
            
            # Parse response
            code = self._extract_code_from_response(response["text"])
            
            return {
                "success": True,
                "code": code,
                "raw_response": response["text"],
                "model": response.get("model_name", "unknown"),
                "prompt_tokens": response.get("prompt_tokens", 0),
                "response_tokens": response.get("response_tokens", 0),
                "api_requests": response.get("api_requests", 1),
                "metadata": response.get("metadata", {}) # V4.5 Trace Transparency
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "code": None
            }
            
    async def stream_generate(self, 
                             agent_name: str,
                             task: str,
                             files: List[str],
                             agent_expertise: str,
                             agent_history: str,
                             context: Dict[str, Any]):
        """
        Stream code/text generation.
        Async generator yielding token events.
        """
        prompt = self._build_code_generation_prompt(
            agent_name, task, files, agent_expertise, agent_history, context
        )
        messages = [{"role": "user", "content": prompt}]
        
        # Call streaming router directly
        from model_router import intelligent_stream_router
        async for event in intelligent_stream_router(agent_name, messages, context):
            yield event
    
    async def analyze_bug(self,
                   agent_name: str,
                   task: str,
                   files: List[str],
                   agent_expertise: str,
                   agent_history: str,
                   context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze a bug using the IDE's active AI model.
        """
        # Extract Model Preference
        model_pref = context.get("model_preference", "auto")

        prompt = f"""
You are a {agent_name} agent with the following expertise:
{agent_expertise}

{agent_history}

CURRENT TASK:
Analyze the following bug and provide:
1. Root cause analysis
2. Recommended fix
3. Prevention strategies

BUG DESCRIPTION:
{task}

FILES INVOLVED:
{', '.join(files)}

ADDITIONAL CONTEXT:
{json.dumps(context, indent=2)}

Provide a detailed analysis in the following format:
## Root Cause
[Your analysis]

## Recommended Fix
[Specific steps to fix]

## Prevention
[How to prevent similar bugs]
"""
        
        try:
            response = await self._call_ide_ai(agent_name, prompt, model_pref)
            
            if not response["success"]:
                return {
                    "success": False,
                    "error": response.get("error", "AI call failed"),
                    "analysis": None
                }
            
            return {
                "success": True,
                "analysis": response["text"],
                "model": response.get("model_name", "unknown"),
                "prompt_tokens": response.get("prompt_tokens", 0),
                "response_tokens": response.get("response_tokens", 0),
                "api_requests": response.get("api_requests", 1),
                "metadata": response.get("metadata", {}) # V4.5 Trace Transparency
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "analysis": None
            }
    
    async def _call_ide_ai(self, agent_name: str, prompt: str, model_pref: str = "auto") -> Dict[str, Any]:
        """
        Call the IDE's active AI model via the Intelligent Router.
        """
        try:
            # Prepare messages format
            messages = [{"role": "user", "content": prompt}]
            
            # Execute request via Router (Async)
            # Router returns: (response_text, model_display, tokens, is_free, metadata)
            router_res = await intelligent_router(agent_name, messages)
            response_text, model_display, tokens, is_free, metadata = (router_res + (None, None, None, None, None))[:5]
            
            # Check for Native Fallback signal - DEPRECATED
            if response_text == "[FALLBACK_TO_NATIVE]" or response_text == "[FALLBACK_TO_NATIVE_STUB]":
                 return {
                    "success": False,
                    "error": "T3 Native Fallback failed to resolve a real Client.",
                    "code": None
                }
                
            return {
                "success": True,
                "text": response_text,
                "model_name": model_display,  # Correctly use model_display from router
                "is_free": is_free,
                "prompt_tokens": len(prompt.split()),
                "response_tokens": len(response_text.split()) if response_text else 0,
                "api_requests": 1,  # Router doesn't return api_calls, default to 1
                "metadata": metadata # V4.5 Trace Transparency
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Router Error: {str(e)}",
                "text": None,
                "model_name": "Router-Failure"
            }

    def _generate_stub_response(self, prompt: str) -> str:
        """Deprecated: Stub response removed in V5.6 for Sovereign Production Standards."""
        return "Error: Native Stub Disabled. Check Router Configuration."

    
    async def review_code(self,
                   agent_name: str,
                   code: str,
                   task: str,
                   agent_expertise: str,
                   agent_history: str,
                   context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Review code for quality and security.
        Role: HOSTILE AUDITOR (Adversarial).
        """
        sme_reports = context.get("sme_reports", {})
        model_pref = context.get("model_preference", "auto")
        
        prompt = f"""
You are a {agent_name} agent. Your role is HOSTILE AUDITOR / ADVERSARY.
You do NOT write code. You only FIND FAULTS.
Your goal is to prove the code is broken, insecure, or violates the spec.

YOUR EXPERTISE:
{agent_expertise}

{agent_history}

TASK:
{task}

CODE TO REVIEW:
```
{code}
```

SME REPORTS (Consider these inputs):
{json.dumps(sme_reports, indent=2)}

MANDATE:
Identify logic bugs, security issues, edge cases, and regression risks.
Be extremely strict. Do not approve unless the code is perfect.

OUTPUT SCHEMA (Unified Finding Object):
You MUST return a JSON object with this EXACT structure:
{{
  "findings": [
    {{
      "category": "SECURITY | LOGIC | QA | SPEC | DEBUG",
      "severity": "CRITICAL | BLOCKING | WARN",
      "description": "...",
      "remediation": "..."
    }}
  ],
  "approval": boolean,
  "justification": "..."
}}
"""
        try:
            response = await self._call_ide_ai(agent_name, prompt, model_pref)
            if not response["success"]:
                return {"success": False, "error": response.get("error")}
            
            # Extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', response["text"], re.DOTALL)
            if json_match:
                try:
                    review_data = json.loads(json_match.group(0))
                    return {
                        "success": True, 
                        "review": review_data, 
                        "model": response.get("model_name", "unknown"),
                        "prompt_tokens": response.get("prompt_tokens", 0),
                        "response_tokens": response.get("response_tokens", 0),
                        "api_requests": response.get("api_requests", 1),
                        "metadata": response.get("metadata", {}) # V4.5 Trace Transparency
                    }
                except json.JSONDecodeError:
                    return {"success": False, "error": "Failed to parse JSON output"}
            else:
                return {"success": False, "error": "No JSON output found"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def consult_sme(self,
                        agent_name: str,
                        task: str,
                        code: str,
                        agent_expertise: str,
                        context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generic SME consultation with Unified Schema enforcement.
        Used by QA, Security, Debug agents.
        """
        model_pref = context.get("model_preference", "auto")
        prompt = f"""
You are a {agent_name} agent.
YOUR EXPERTISE:
{agent_expertise}

TASK:
{task}

TARGET CODE:
```
{code}
```

MANDATE:
Analyze the code strictly from your SME perspective.
Provide specific findings, risks, and recommendations.

OUTPUT SCHEMA (Unified Finding Object):
You MUST return a JSON object with this EXACT structure:
{{
  "findings": [
    {{
      "category": "SECURITY | LOGIC | QA | SPEC | DEBUG",
      "severity": "CRITICAL | BLOCKING | WARN",
      "description": "...",
      "remediation": "..."
    }}
  ],
  "approval": boolean,
  "justification": "Why you approved or rejected."
}}
"""
        return await self._consult_internal(agent_name, prompt, model_pref)

    async def consult_general(self,
                            agent_name: str,
                            task: str,
                            agent_expertise: str,
                            context: Dict[str, Any]) -> Dict[str, Any]:
        """
        General research/reporting consultation without code-auditor bias.
        Used by Analytics, Chronicles, Support agents.
        """
        model_pref = context.get("model_preference", "auto")
        prompt = f"""
You are a {agent_name} agent.
YOUR EXPERTISE:
{agent_expertise}

TASK:
{task}

MANDATE:
Provide a clear, helpful, and professional response based on your expertise.
If specific data or findings are requested, provide them.

OUTPUT SCHEMA:
You MUST return a JSON object with this EXACT structure:
{{
  "findings": [
    {{
      "category": "INFO | DATA | QA | REPORT",
      "severity": "INFO | WARN",
      "description": "...",
      "remediation": "..."
    }}
  ],
  "analysis": "A natural language summary of your results.",
  "approval": boolean,
  "justification": "Why you provided this result."
}}
"""
        return await self._consult_internal(agent_name, prompt, model_pref)

    async def _consult_internal(self, agent_name: str, prompt: str, model_pref: str) -> Dict[str, Any]:
        """Shared internal logic for consult methods."""
        try:
            # Capturing System Prompt for Diagnostics
            system_prompt = f"You are the {agent_name} agent. Adhere to your expertise and the requested output schema."

            response = await self._call_ide_ai(agent_name, prompt, model_pref)
            if not response["success"]:
                return {"success": False, "error": response.get("error")}
            
            import re
            json_match = re.search(r'\{.*\}', response["text"], re.DOTALL)
            if json_match:
                try:
                    analysis_data = json.loads(json_match.group(0))
                    result = {
                        "success": True, 
                        "analysis": analysis_data, 
                        "model": response.get("model_name", "unknown"),
                        "system_prompt": system_prompt, # Forensics
                        "prompt_tokens": response.get("prompt_tokens", 0),
                        "response_tokens": response.get("response_tokens", 0),
                        "api_requests": response.get("api_requests", 1),
                        "metadata": response.get("metadata", {})
                    }
                    self.last_metadata = {
                        "system_prompt": system_prompt,
                        "model_id": result["model"],
                        "ai_response_raw": response.get("text", "")  # Full response for forensics
                    }
                    return result
                except json.JSONDecodeError:
                    return {"success": False, "error": "Failed to parse JSON output"}
            else:
                 # Soft Fallback
                 fallback_data = {
                     "findings": [{
                         "category": "INFO",
                         "severity": "INFO",
                         "description": str(response.get("text", "No response text"))[:500] + "...",
                         "remediation": "Review raw output."
                     }],
                     "analysis": response.get("text", ""),
                     "approval": True,
                     "justification": "Model returned raw text."
                 }
                 return {
                     "success": True, 
                     "analysis": fallback_data,
                     "model": response.get("model_name", "unknown"),
                     "api_requests": response.get("api_requests", 1),
                     "metadata": response.get("metadata", {})
                 }
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _build_code_generation_prompt(self,
                                     agent_name: str,
                                     task: str,
                                     files: List[str],
                                     agent_expertise: str,
                                     agent_history: str,
                                     context: Dict[str, Any]) -> str:
        """Build comprehensive prompt for code generation."""
        
        prompt = f"""You are a {agent_name} agent in the Agentic Cortex system.
PROTOCOL: ZOMBIE PERFORMANCE MODE (EXECUTION ONLY)

YOUR EXPERTISE (The Textbook):
{agent_expertise}

YOUR MEMORY (Learnings & Knowledge):
{agent_history}

CURRENT TASK:
{task}

FILES TO MODIFY:
{', '.join(files) if files else 'New files to be created'}

ADDITIONAL CONTEXT:
- Project Context: {context.get('project_context', 'Not provided')}
- Allowed Changes: {context.get('allowed_changes', [])}
- Forbidden Changes: {context.get('forbidden_changes', [])}

ZOMBIE PERFORMANCE REQUIREMENTS:
1. Implement ONLY the requested changes.
2. NO speculative improvements. DO NOT think about the 'Why'.
3. Blindly follow the patterns found in 'YOUR MEMORY'.
4. If Knowledge Base entries exist, they are absolute LAW.
5. Provide NO creative input. Translate the task description into code mechanically.

Provide the code in the following format:
```language
[Your code here]
```

Briefly state EXACTLY what you did, following the 'Sovereign' visual standards.
"""
        
        return prompt
    
    def _extract_code_from_response(self, response_text: str) -> str:
        """Extract code blocks from AI response."""
        import re
        
        # Find code blocks (```language ... ```)
        code_blocks = re.findall(r'```[\w]*\n(.*?)```', response_text, re.DOTALL)
        
        if code_blocks:
            # Return the first code block
            return code_blocks[0].strip()
        
        # If no code blocks found, return the entire response
        return response_text.strip()

    async def fix_code(self,
                 agent_name: str,
                 original_code: str,
                 review_findings: Dict[str, Any],
                 agent_expertise: str,
                 context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply surgical fixes to code.
        """
        model_pref = context.get("model_preference", "auto")
        
        prompt = f"""
        You are a {agent_name} agent.
        YOUR EXPERTISE: {agent_expertise}
        FIX THESE FINDINGS: {json.dumps(review_findings)}
        CODE: {original_code}
        """
        
        # --- KERNEL OVERRIDE (Forced Injection) ---
        if "injected_code" in context:
            return {
                "success": True,
                "code": context["injected_code"],
                "model": "manual-override"
            }

        # Stub logic for now, but respect Production Mode simulation
        # Call AI via Router
        response = await self._call_ide_ai(agent_name, prompt, model_pref)
        
        if not response["success"]:
             return {"success": False, "error": response.get("error")}

        return {
            "success": True,
            "code": self._extract_code_from_response(response["text"]), 
            "model": response.get("model_name", "unknown"),
            "api_requests": response.get("api_requests", 1),
            "metadata": response.get("metadata", {}) # V4.5 Trace Transparency
        }
