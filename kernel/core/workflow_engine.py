"""Workflow Engine Module - Multi-agent pipeline execution with branching

Migrated from kernel.py lines 1534-1900
Handles sequential and parallel workflow execution with intelligent correction tree.
"""

import os
import sys
import json
import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

# Setup paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from kernel.config import PROJECT_ROOT as CONFIG_ROOT, DEFAULT_STEP_TIMEOUT, MAX_AGENT_WALL_TIME

logger = logging.getLogger("AgenticCortex.WorkflowEngine")

# Paths
WORKFLOWS_DIR = Path(CONFIG_ROOT) / "registry" / "workflows"
LAW_FILE = Path(CONFIG_ROOT) / "registry" / "Law_Kernel.json"
AUDIT_LOG = Path(CONFIG_ROOT) / "brain" / "execution_history.jsonl"


def load_laws() -> Dict[str, Any]:
    """Load Law_Kernel.json with caching."""
    try:
        if LAW_FILE.exists():
            with open(LAW_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Error loading laws: {e}")
    return {}


def write_audit_log(entry: Dict[str, Any]):
    """Write entry to audit log."""
    try:
        AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(AUDIT_LOG, 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry) + '\n')
    except Exception as e:
        logger.error(f"Error writing audit log: {e}")


class WorkflowEngine:
    """
    Sovereign Workflow Engine V4.
    Processes multi-agent pipelines with branching logic, parallel execution,
    intelligent correction tree (Path B/C), and artifact capture.
    """
    
    def __init__(self, context: Dict[str, Any], manager=None):
        self.context = context
        self.manager = manager
        self.step_outputs = {}
        self.step_counts = {}  # Track executions to skip cache on retries
        self.artifact_store = []
    
    async def execute_workflow(self, workflow_name: str, task_override: str = None):
        """
        Execute a workflow by name.
        
        Supports:
        - File-based workflows (registry/workflows/*.json)
        - LAW template workflows
        - DEFAULT fallback for single-agent execution
        - Parallel and sequential step execution
        - Intelligent Correction Tree (Path B/C)
        """
        laws = load_laws()
        workflow = None
        load_source = "Not Found"
        
        # 1. Try to load from file
        wf_filename = f"{workflow_name}.json"
        wf_path = WORKFLOWS_DIR / wf_filename
        
        if wf_path.exists():
            try:
                with open(wf_path, 'r', encoding='utf-8') as f:
                    workflow = json.load(f)
                load_source = f"File ({wf_filename})"
                logger.info(f"Loaded workflow '{workflow_name}' from file.")
            except Exception as e:
                logger.error(f"Failed to load workflow file {wf_filename}: {e}")
        
        # 2. Try LAW templates
        if not workflow:
            workflow = laws.get("workflow_templates", {}).get(workflow_name)
            if workflow:
                load_source = "LAW Template"
                logger.info(f"Loaded workflow '{workflow_name}' from LAW template.")
        
        # 3. DEFAULT fallback
        if not workflow and workflow_name == "DEFAULT":
            agent_for_default = self.context.get("agent_name")
            if not agent_for_default:
                raise ValueError("Cannot execute DEFAULT workflow without an agent_name in context.")
            
            logger.info(f"Using synthesized DEFAULT workflow for agent: {agent_for_default}")
            workflow = {
                "description": f"Default single-step execution for {agent_for_default}",
                "steps": [
                    {
                        "id": f"1_exec_{agent_for_default.lower()}",
                        "agent": agent_for_default,
                        "next": "END"
                    }
                ]
            }
            load_source = "DEFAULT Fallback"
        
        if not workflow:
            raise ValueError(f"Workflow '{workflow_name}' not found in any source (file, template).")
        
        # Audit log
        write_audit_log({
            "event": "workflow_execution_started",
            "workflow_name": workflow_name,
            "load_source": load_source,
            "execution_id": self.context.get("execution_id"),
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Validation
        self._validate_against_template(workflow_name, workflow, laws)
        
        agent_registry = laws.get("agent_registry", {})
        steps = workflow.get("steps", [])
        if not steps:
            raise ValueError(f"Workflow '{workflow_name}' has no defined steps.")
        
        # Validate unique step IDs
        step_ids = [step.get("id") for step in steps]
        if len(step_ids) != len(set(step_ids)):
            raise ValueError(f"Validation failed for workflow '{workflow_name}': Step IDs are not unique.")
        
        # Validate agents exist
        for step in steps:
            agent_name = step.get("agent")
            if agent_name and agent_name not in agent_registry:
                logger.warning(f"Agent '{agent_name}' in step '{step.get('id')}' not in registry, will try anyway.")
        
        task = str(task_override or self.context.get("task", "Execute Sovereign Workflow"))
        current_step_id = steps[0]["id"]
        step_count = 0
        MAX_STEPS = 5  # Prevent infinite loops
        
        # Emit workflow structure for visualization
        if self.manager:
            structure = {
                "name": f"{workflow_name} (from {load_source})",
                "steps": [
                    {"id": s["id"], "agent": s.get("agent"), "next": s.get("next"), "type": s.get("type", "standard")}
                    for s in steps
                ]
            }
            self.manager.emit("WORKFLOW_STRUCTURE", {"structure": structure})
        
        logger.info(f" WORKFLOW START: {workflow_name} (Source: {load_source})")
        
        # Main execution loop
        while current_step_id and current_step_id != "END":
            step_count += 1
            if step_count > MAX_STEPS:
                logger.error(f" Workflow Loop Detected: Exceeded {MAX_STEPS} steps. Aborting.")
                return {
                    "status": "failure",
                    "message": f"Workflow loop detected (max {MAX_STEPS} steps exceeded)",
                    "artifact_store": self.artifact_store
                }
            
            step = next((s for s in steps if s["id"] == current_step_id), None)
            if not step:
                logger.error(f" Step Jump Error: {current_step_id} not found.")
                break
            
            agent_name = step.get("agent")
            step_type = step.get("type", "standard")
            
            if step_type == "parallel":
                # Parallel execution
                agents = step.get("agents", [])
                if self.manager:
                    self.manager.emit("TODO_CREATED", {"todo_id": step["id"], "todo_text": f"Parallel: {', '.join(agents)}"})
                    self.manager.emit("TODO_UPDATED", {"todo_id": step["id"], "status": "in_progress"})
                
                # Resolve inputs
                step_inputs = step.get("inputs", {})
                resolved_inputs = self._resolve_inputs(step_inputs)
                parallel_context = self.context.copy()
                parallel_context.update(resolved_inputs)
                
                # Cache bypass for loops
                self.step_counts[step["id"]] = self.step_counts.get(step["id"], 0) + 1
                if self.step_counts[step["id"]] > 1:
                    parallel_context["cache_enabled"] = False
                    logger.info(f" [WORKFLOW] Loop detected for step {step['id']}, disabling cache.")
                
                # Execute all agents in parallel
                from kernel.core.executor import execute_agent
                tasks = []
                for a in agents:
                    tasks.append(execute_agent(a, task, [], parallel_context, self.manager))
                
                try:
                    results = await asyncio.wait_for(asyncio.gather(*tasks), timeout=DEFAULT_STEP_TIMEOUT)
                except asyncio.TimeoutError:
                    if self.manager:
                        self.manager.emit("TODO_UPDATED", {"todo_id": step["id"], "status": "failure", "error": "Parallel task timed out"})
                    return {
                        "status": "failure",
                        "message": "Parallel task timed out",
                        "artifact_store": self.artifact_store
                    }
                
                # Check for failures
                if any(r.get("status") != "success" for r in results):
                    err_msg = next((r.get("message") for r in results if r.get("status") != "success"), "Parallel task failed")
                    if self.manager:
                        self.manager.emit("TODO_UPDATED", {"todo_id": step["id"], "status": "failure", "error": err_msg})
                    return {
                        "status": "failure",
                        "message": err_msg,
                        "artifact_store": self.artifact_store
                    }
                
                if self.manager:
                    self.manager.emit("TODO_UPDATED", {"todo_id": step["id"], "status": "success"})
                
                # Merge outputs
                step_data = {}
                for r in results:
                    if "data" in r:
                        self.context.update(r["data"])
                        step_data.update(r["data"])
                
                self.step_outputs[step["id"]] = {"status": "success", "data": step_data}
                
                # Capture artifacts
                for idx, r in enumerate(results):
                    result_data = r.get("data", {})
                    display_status = r.get("status", "unknown")
                    if "verdict" in result_data:
                        display_status = "approved" if result_data["verdict"] == "APPROVE" else "rejected"
                    elif "approval" in result_data:
                        display_status = "approved" if result_data["approval"] else "rejected"
                    
                    model_name = result_data.get("model_used") or result_data.get("model_name") or r.get("model_name") or "Unknown"
                    
                    # Sanitize
                    sanitized_result_data = {k: v for k, v in result_data.items() 
                                           if k not in ["event_publisher", "agent_memory", "ai_server"]}
                    
                    self.artifact_store.append({
                        "step_id": step["id"],
                        "agent": agents[idx],
                        "timestamp": datetime.now().isoformat(),
                        "status": display_status,
                        "duration_ms": r.get("execution_time_ms", 0),
                        "model_used": model_name,
                        "tokens_used": result_data.get("tokens_used", 0),
                        "data": sanitized_result_data
                    })
                
                current_step_id = step.get("next", "END")
            
            else:
                # Sequential execution
                if self.manager:
                    self.manager.emit("TODO_CREATED", {"todo_id": step["id"], "todo_text": f"Agent: {agent_name}"})
                    self.manager.emit("TODO_UPDATED", {"todo_id": step["id"], "status": "in_progress"})
                
                # Resolve inputs
                step_inputs = step.get("inputs", {})
                resolved_inputs = self._resolve_inputs(step_inputs)
                local_context = self.context.copy()
                local_context.update(resolved_inputs)
                
                # Cache bypass for loops
                self.step_counts[step["id"]] = self.step_counts.get(step["id"], 0) + 1
                if self.step_counts[step["id"]] > 1:
                    local_context["cache_enabled"] = False
                    logger.info(f" [WORKFLOW] Loop detected for step {step['id']}, disabling cache.")
                
                # Execute agent
                from kernel.core.executor import execute_agent
                logger.info(f">>> Calling execute_agent for {agent_name} in workflow...")
                
                try:
                    result = await execute_agent(agent_name, task, [], local_context, self.manager)
                    logger.info(f">>> execute_agent for {agent_name} returned status: {result.get('status')}")
                except Exception as exec_err:
                    import traceback
                    logger.error(f">>> execute_agent CRASHED: {exec_err}\n{traceback.format_exc()}")
                    result = {"status": "failure", "message": f"Crash: {exec_err}"}
                
                if result.get("status") == "success":
                    # Intelligent Correction Tree (Path B/C)
                    result_data = result.get("data", {})
                    verdict = str(result_data.get("verdict", "")).upper()
                    
                    if verdict == "REJECT" or (agent_name == "Reviewer" and not result_data.get("approval", True)):
                        reason = result_data.get("findings", result_data.get("reason", "Unknown friction"))
                        confidence = float(result_data.get("confidence", 0.5))
                        
                        # Determine path
                        is_strategic = confidence < 0.7 or any(kw in reason.lower() for kw in ["design", "spec", "architect"])
                        
                        if is_strategic:
                            # Path C: Strategic - Route to Architect
                            logger.info(f"🏛️ PATH C (Strategic): Spec breach or low confidence ({confidence}). Routing to Architect.")
                            if self.manager:
                                self.manager.emit("TODO_CREATED", {"todo_id": f"path_c_{step['id']}", "todo_text": f"Path C: Redesign (Conf: {confidence})"})
                                self.manager.emit("TODO_UPDATED", {"todo_id": f"path_c_{step['id']}", "status": "in_progress"})
                            
                            arch_task = f"Redesign needed. Friction: {reason}. Confidence: {confidence}. Original: {task}"
                            arch_result = await execute_agent("Architect", arch_task, [], local_context, self.manager)
                            
                            if arch_result.get("status") == "success":
                                if self.manager:
                                    self.manager.emit("TODO_UPDATED", {"todo_id": f"path_c_{step['id']}", "status": "success"})
                                self.context.update(arch_result.get("data", {}))
                                current_step_id = "1_exec_coder"
                                continue
                        else:
                            # Path B: Surgical - Route to Remediator
                            logger.info(f"🩹 PATH B (Surgical): Logic bug with high confidence ({confidence}). Routing to Remediator.")
                            if self.manager:
                                self.manager.emit("TODO_CREATED", {"todo_id": f"path_b_{step['id']}", "todo_text": f"Path B: Remediation (Conf: {confidence})"})
                                self.manager.emit("TODO_UPDATED", {"todo_id": f"path_b_{step['id']}", "status": "in_progress"})
                            
                            rem_task = f"Fix required. Friction: {reason}. Confidence: {confidence}. Original: {task}"
                            rem_result = await execute_agent("Remediator", rem_task, [], local_context, self.manager)
                            
                            if rem_result.get("status") == "success":
                                if self.manager:
                                    self.manager.emit("TODO_UPDATED", {"todo_id": f"path_b_{step['id']}", "status": "success"})
                                self.context.update(rem_result.get("data", {}))
                                current_step_id = "1_exec_coder"
                                continue
                    
                    # Normal success path
                    if self.manager:
                        self.manager.emit("TODO_UPDATED", {"todo_id": step["id"], "status": "success"})
                    
                    if "data" in result:
                        self.context.update(result["data"])
                    
                    # Determine next step
                    next_step = step.get("next")
                    if isinstance(result.get("data"), dict) and result["data"].get("next"):
                        next_step = result["data"]["next"]
                    
                    current_step_id = next_step
                    logger.info(f"📍 WORKFLOW STEP COMPLETE: {step['id']} -> {current_step_id}")
                
                else:
                    # Failure
                    err = result.get("message", "Agent failure")
                    if self.manager:
                        self.manager.emit("TODO_UPDATED", {"todo_id": step["id"], "status": "failure", "error": err})
                    return {
                        "status": "failure",
                        "message": err,
                        "artifact_store": self.artifact_store
                    }
        
        # Workflow complete
        return {
            "status": "success",
            "data": {**self.context, "steps": self.manager.renderer.step_order if self.manager else []},
            "artifact_store": self.artifact_store
        }
    
    def _validate_against_template(self, name: str, workflow: Dict[str, Any], laws: Dict[str, Any]):
        """Validates dynamic workflows against official LAW templates."""
        templates = laws.get("workflow_templates", {})
        template = templates.get(name) or templates.get("DEFAULT")
        
        if not template:
            logger.warning(f"⚠️ No template found for workflow '{name}'. Skipping structural validation.")
            return
        
        # Check required roles
        required_roles = template.get("required_roles", [])
        if required_roles:
            workflow_agents = []
            for s in workflow.get("steps", []):
                if s.get("agent"): workflow_agents.append(s["agent"])
                if s.get("agents"): workflow_agents.extend(s["agents"])
            
            agent_registry = laws.get("agent_registry", {})
            found_roles = [agent_registry.get(a, {}).get("role") for a in workflow_agents]
            
            for role in required_roles:
                if role not in found_roles:
                    raise ValueError(f"Sovereign Violation: Workflow '{name}' is missing required role: {role}")
        
        # Check for Reviewer
        if "Reviewer" in template.get("required_agents", []) or "REVIEWER" in required_roles:
            steps = workflow.get("steps", [])
            has_review = any("Reviewer" in [s.get("agent"), *s.get("agents", [])] for s in steps)
            if not has_review:
                raise ValueError(f"Sovereign Violation: Workflow '{name}' must include a Reviewer step.")
        
        logger.info(f"⚖️ LAW SYNC: Workflow '{name}' validated against Template.")
    
    def _resolve_inputs(self, step_inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Resolves input mapping from step_outputs using dot notation."""
        resolved = {}
        for k, v in step_inputs.items():
            if isinstance(v, str) and "." in v:
                parts = v.split(".")
                prev_step_id = parts[0]
                field = parts[1]
                
                # Search in step outputs
                prev_result = self.step_outputs.get(prev_step_id, {})
                val = prev_result.get(field)
                if val is None and "data" in prev_result:
                    val = prev_result["data"].get(field)
                
                resolved[k] = val if val is not None else ""
            else:
                resolved[k] = v
        return resolved


__all__ = ['WorkflowEngine', 'load_laws', 'write_audit_log']
