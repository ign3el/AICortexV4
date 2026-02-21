"""
Agentic Cortex - AI-Powered Coder Agent
Production-ready implementation with AI integration and agent memory
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any
import os
import time
import sys
import copy

from policy_checker import PolicyChecker

class CoderAgent(BaseAgent):
    """
    The Coder agent is responsible for writing and modifying code files.
    It is the ONLY agent authorized to write to source code files.
    
    Production-Ready Features:
    - AI-powered code generation (Beta mode)
    - Agent memory (learns from past executions)
    - Policy validation (pre-write checks)
    - Staging area support
    - Mode-aware execution (alpha vs beta)
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "EXECUTOR"
        self.staging_dir = self.context.get("staging_dir", None)
        self.home_dir = self.context.get("home", "")
        
        # Initialize specialized components
        self.agent_memory = None
        self.policy_checker = PolicyChecker()
        
        if self.ai_server:
            self.log(f"AI integration active (mode: {self.mode})")
        
        # Expertise is now loaded dynamically by BaseAgent from protocols/coder.md
    
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a coding task with AI-powered generation and validation.
        """
        start_time = time.time()
        self.log(f"Received task: {task}")
        self.log(f"Mode: {self.mode}")
        self.log(f"Available tools: {tools}")
        
        # Parse task (handle both string and structured Task)
        task_desc = task if isinstance(task, str) else task.get("description", str(task))
        task_type = context.get("task_type", "feature")
        files_involved = context.get("files", [])
        
        # Standardize file reading for context awareness
        code_content = self._read_file_from_context(context)
        if code_content:
            self.log(f"Read {len(code_content)} chars from target file as context")
        
        # Force Production Execution
        result = await self._execute_production(task_desc, task_type, files_involved, tools, context)
        
        # Add execution metadata
        execution_time = int((time.time() - start_time) * 1000)
        result["execution_time_ms"] = execution_time
        result["agent"] = self.name
        result["mode"] = self.mode
        
        self.log(f"Task completed in {execution_time}ms")
        return result
    
    async def _execute_production(self, task: str, task_type: str, files: List[str], tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Production mode: Real AI-powered execution."""
        self.log("Executing in PRODUCTION mode (AI-powered)")
        
        # --- V5.0 PROTOCOL START ---
        self.publish_event("AGENT_ACTIVATED")
        self.publish_event("AGENT_PLAN_PUBLISHED", {"plan": f"Executing coding task for {', '.join(files)}"})
        
        # Define Live TODOs for this agent's internal phases
        self.publish_event("TODO_CREATED", {"todo_id": "gen_code", "todo_text": "AI Code Generation"})
        self.publish_event("TODO_CREATED", {"todo_id": "val_policy", "todo_text": "Policy Validation"})
        if self.staging_dir:
            self.publish_event("TODO_CREATED", {"todo_id": "write_staging", "todo_text": "Staging Area Write"})
        # ---------------------------
        
        # 0. Intent Check (V1.5 Enforcement)
        allowed_files = context.get("allowed_changes", [])
        if allowed_files:
            for f in files:
                # Strict Intent Validation
                if f not in allowed_files:
                     err_msg = f"Intent Violation: File {f} not in allowed_changes"
                     self.log(err_msg, "ERROR")
                     return {
                         "status": "failure",
                         "message": err_msg,
                         "files_changed": [],
                         "errors": [err_msg],
                         "data": {}
                     }

        try:
            # Step 1: Get agent memory (History + Knowledge)
            agent_history = ""
            if self.memory:
                # History (limit=50 for Coder)
                history_text = self.memory.format_history_for_ai(self.name, limit=50)
                if "No previous executions" not in history_text:
                    agent_history += f"\\n=== 🧠 PAST LEARNINGS ({self.name}) ===\\n{history_text}\\n"
                
                # Knowledge Base (Search based on task)
                kb_context = self.memory.get_knowledge_context(task)
                if kb_context:
                    agent_history += kb_context
                
                history_count = len(self.memory.get_agent_history(self.name))
                self.log(f"Loaded {history_count} past executions + KB context")
            
            # Step 2: Call AI for code generation
            self.publish_event("TODO_UPDATED", {"todo_id": "gen_code", "status": "in_progress"})
            self.log("Calling IDE's active AI model for code generation...")
            ai_response = await self.ai_server.generate_code(
                agent_name=self.name,
                task=task,
                files=files,
                agent_expertise=self.sme_expertise,
                agent_history=agent_history,
                context=context
            )
            
            if not ai_response["success"]:
                self.publish_event("TODO_UPDATED", {"todo_id": "gen_code", "status": "failure", "error": f"AI generation failed: {ai_response.get('error')}"})
                return {
                    "status": "failure",
                    "message": f"AI generation failed: {ai_response.get('error', 'Unknown error')}",
                    "files_changed": [],
                    "files_created": [],
                    "files_deleted": [],
                    "tests_run": False,
                    "errors": [ai_response.get('error', 'AI generation failed')],
                    "warnings": [],
                    "handoff_required": False,
                    "data": {},
                    "metadata": ai_response.get("metadata", {}) # V4.5 Trace Transparency
                }
            
            generated_code = ai_response["code"]
            model_used = ai_response.get("model", "unknown")
            api_requests = ai_response.get("api_requests", 0)
            self.log(f"AI ({model_used}) generated {len(generated_code)} characters of code")
            self.publish_event("TODO_UPDATED", {"todo_id": "gen_code", "status": "success"})
            
            # Step 3: Validate with Policy Checker
            self.publish_event("TODO_UPDATED", {"todo_id": "val_policy", "status": "in_progress"})
            self.log("Running policy validation...")
            violations = []
            for file_path in files:
                file_violations = self.policy_checker.check_file_write(file_path, generated_code)
                violations.extend(file_violations)
            
            # Check for errors
            if self.policy_checker.has_errors():
                self.log("SCREAM & HEAL: Policy violation detected. Attempting self-remediation...", "WARN")
                error_messages = [v.message for v in violations if v.severity == "error"]
                
                # If we haven't tried to fix it yet, try one more time
                if not context.get("remediation_attempt"):
                    context["remediation_attempt"] = True
                    remedy_prompt = f"The previous code failed policy validation with the following errors:\n" + "\n".join(error_messages) + "\nPlease rewrite the code to comply with these policies."
                    
                    # Add to history for the AI to see the failure
                    self.log(f"Remediation Prompt: {remedy_prompt}")
                    
                    # Recursive call for one retry
                    return await self.execute(task + "\n\n" + remedy_prompt, tools, context)
                
                self.publish_event("TODO_UPDATED", {"todo_id": "val_policy", "status": "failure", "error": f"Policy validation failed after remediation attempt: {error_messages[0]}"})
                return {
                    "status": "failure",
                    "message": "Policy validation failed after remediation attempt",
                    "files_changed": [],
                    "files_created": [],
                    "files_deleted": [],
                    "tests_run": False,
                    "errors": error_messages,
                    "warnings": [v.message for v in violations if v.severity == "warning"],
                    "handoff_required": False,
                    "data": {
                        "policy_violations": [v.to_dict() for v in violations]
                    }
                }
            
            self.publish_event("TODO_UPDATED", {"todo_id": "val_policy", "status": "success"})

            # Step 4: Write to staging area (V4.3 Sovereign Transaction)
            if files:
                from kernel.core.transaction_manager import get_transaction_manager
                tx_mgr = get_transaction_manager()
                
                self.publish_event("TODO_UPDATED", {"todo_id": "write_staging", "status": "in_progress"})
                target_file = files[0]
                
                try:
                    # Use Central Transaction Manager
                    tx_mgr.stage_file_write(target_file, generated_code)
                    self.log(f"WRITTEN TO TRANSACTION STAGING: {target_file}")
                    self.publish_event("TODO_UPDATED", {"todo_id": "write_staging", "status": "success"})
                    
                except Exception as e:
                    self.publish_event("TODO_UPDATED", {"todo_id": "write_staging", "status": "failure", "error": str(e)})
                    self.log(f"Transaction Staging failed: {e}", "ERROR")

            # Step 5: Prepare V2 Output (Stateless)
            # Map Policy Violations to Unified Schema
            unified_findings = []
            for v in violations:
                 unified_findings.append({
                     "category": "POLICY",
                     "severity": "WARN" if v.severity == "warning" else "CRITICAL",
                     "description": v.message,
                     "remediation": "Fix per policy"
                 })

            # Step 5: Sovereign Seal & Metadata Injection
            seal = "/* 🛡️ CORTEX SOVEREIGN V4-LTS */\n"
            if not generated_code.startswith(seal):
                generated_code = seal + generated_code

            # Return structured data for Engine to save
            v2_artifact = {
                "agent": self.name,
                "role": self.role,
                "mode": self.mode,
                "task": task,
                "files": files,
                "findings": unified_findings,
                "approval": not self.policy_checker.has_errors(),
                "justification": "Policy check passed" if not self.policy_checker.has_errors() else "Policy violations detected",
                "generated_code": generated_code,
                "timestamp": time.time(),
                "api_requests": api_requests,
                "model_used": model_used,
                "metadata": ai_response.get("metadata", {}) # V4.5 Trace Transparency
            }
            
            # Step 6: Return success
            warnings = [v.message for v in violations if v.severity == "warning"]
            
            return {
                "status": "success",
                "message": f"AI-powered code generation complete: {task}",
                "files_changed": files,
                "files_created": [],
                "files_deleted": [],
                "tests_run": False,
                "tests_passed": None,
                "tests_failed": None,
                "errors": [],
                "warnings": warnings,
                "handoff_required": False,
                "next_agent": None,
                "data": v2_artifact,
                "metadata": ai_response.get("metadata", {}) # V4.5 Trace Transparency
            }
        
        except Exception as e:
            self.log(f"Beta execution error: {e}", "ERROR")
            return {
                "status": "failure",
                "message": f"Beta execution failed: {str(e)}",
                "files_changed": [],
                "files_created": [],
                "files_deleted": [],
                "tests_run": False,
                "errors": [str(e)],
                "warnings": [],
                "handoff_required": False,
                "data": {}
            }
