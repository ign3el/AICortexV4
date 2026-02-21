"""Workflows API Module - Workflow execution and orchestration endpoints

Includes:
- /api/orchestrate - AI intent analysis and routing
- /api/workflows/{name}/run - Execute workflows
- Workflow management endpoints
"""

import os
import sys
import json
import uuid
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

# Setup paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import kernel components
from kernel.config import PROJECT_ROOT as CONFIG_ROOT, KERNEL_VERSION
from kernel.core.workflow_engine import WorkflowEngine, load_laws
from kernel.core.executor import execute_agent, ExecutionEventManager
from kernel.services.telemetry import telemetry_collector

router = APIRouter(prefix="/api", tags=["workflows"])

# Pydantic models
class OrchestrateRequest(BaseModel):
    input: str
    model: Optional[str] = Field(default=None, description="Force specific model or 'auto'")

class OrchestrateResponse(BaseModel):
    intent: str
    agent: str
    message: str
    steps: list
    estimates: Dict[str, str]

class WorkflowRunRequest(BaseModel):
    task: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    async_mode: bool = False


@router.post("/orchestrate", response_model=OrchestrateResponse)
async def orchestrate_intent(request: OrchestrateRequest):
    """
    V5.0 Spec: Real-Time AI Orchestration.
    
    Analyzes user input to determine intent (Chat vs Execute Task)
    and routes to appropriate agent with execution plan.
    """
    try:
        from kernel.model_router import get_client, intelligent_router
        
        user_input = request.input
        forced_model = request.model
        
        if forced_model == "auto":
            forced_model = None
        
        system_prompt = (
            "You are the Sovereign Orchestrator. Analyze the user's input.\n"
            "Determine if the user wants to CHAT (casual, questions) or EXECUTE a task (code, debug, create).\n"
            "Return valid JSON ONLY:\n"
            "{\n"
            '  "intent": "Chat" | "Execute Task",\n'
            '  "agent": "Executive" | "Coder" | "Architect" | "Validator",\n'
            '  "message": "<natural language response>",\n'
            '  "steps": [{"id": "1", "description": "...", "files": []}] (Only if Execute),\n'
            '  "estimates": {"time": "~Xs", "risk": "low"}\n'
            "}\n"
            "For 'Chat', be warm, helpful, and professional ('I'm doing well, ready to build!').\n"
            "For 'Execute', be precise and break down the task into clear steps."
        )
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]
        
        # Select Client
        client = None
        model_id = "meta-llama/llama-3.3-70b-instruct:free"  # Default
        
        if forced_model and forced_model != "auto":
            model_id = forced_model
            provider = "openrouter"
            if "gemini" in model_id.lower() or "google" in model_id.lower():
                provider = "openrouter"
            if "claude" in model_id.lower():
                provider = "openrouter"
            if "native" in model_id.lower():
                provider = "native"
            
            client = get_client(provider, model_id)
        
        # Call LLM
        content = ""
        if client:
            try:
                response = await client.chat.completions.create(
                    model=model_id,
                    messages=messages,
                    timeout=15,
                    temperature=0.3,
                    response_format={"type": "json_object"}
                )
                content = response.choices[0].message.content
            except Exception as e:
                # Fallback to router
                client = None
        
        if not client:
            # Use intelligent router
            content, model_used, tokens, fallback, meta = await intelligent_router("Executive", messages)
        
        # Parse JSON response
        try:
            import re
            json_match = re.search(r"\{.*\}", content, re.DOTALL)
            if json_match:
                plan = json.loads(json_match.group(0))
                return OrchestrateResponse(**plan)
            else:
                raise ValueError("No JSON found in response")
        except Exception as e:
            # Fallback
            return OrchestrateResponse(
                intent="Chat",
                agent="Executive",
                message=content or "I processed your request, but couldn't structure the plan. Shall we discuss?",
                steps=[],
                estimates={"time": "0s", "risk": "low"}
            )
    
    except Exception as e:
        return OrchestrateResponse(
            intent="Chat",
            agent="Executive",
            message=f"Orchestrator Offline: {str(e)}",
            steps=[],
            estimates={"time": "0s", "risk": "low"}
        )


@router.post("/workflows/{workflow_name}/run")
async def run_workflow(workflow_name: str, request: WorkflowRunRequest):
    """
    Execute a workflow by name.
    
    Supports multi-agent pipelines with parallel execution,
    branching logic, and intelligent correction tree.
    """
    try:
        # Generate execution ID
        execution_id = str(uuid.uuid4())
        
        # Create event manager
        manager = ExecutionEventManager(
            execution_id=execution_id,
            task=request.task or f"Execute workflow: {workflow_name}",
            agent_name="WorkflowEngine"
        )
        
        # Create workflow engine
        context = {
            "execution_id": execution_id,
            "task": request.task,
            **request.context
        }
        
        engine = WorkflowEngine(context=context, manager=manager)
        
        if request.async_mode:
            # Run in background
            asyncio.create_task(engine.execute_workflow(workflow_name, request.task))
            return {
                "status": "queued",
                "execution_id": execution_id,
                "workflow": workflow_name,
                "message": "Workflow execution started in background"
            }
        else:
            # Run synchronously
            result = await engine.execute_workflow(workflow_name, request.task)
            return {
                "status": result.get("status"),
                "execution_id": execution_id,
                "workflow": workflow_name,
                "data": result.get("data"),
                "artifacts": result.get("artifact_store", [])
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")


@router.get("/workflows")
async def list_workflows():
    """List all available workflows from files and LAW templates."""
    try:
        laws = load_laws()
        workflows = []
        
        # Get file-based workflows
        workflows_dir = os.path.join(CONFIG_ROOT, "registry", "workflows")
        if os.path.exists(workflows_dir):
            for filename in os.listdir(workflows_dir):
                if filename.endswith(".json"):
                    workflows.append({
                        "name": filename.replace(".json", ""),
                        "source": "file",
                        "type": "dynamic"
                    })
        
        # Get LAW template workflows
        templates = laws.get("workflow_templates", {})
        for name in templates.keys():
            if not any(w["name"] == name for w in workflows):
                workflows.append({
                    "name": name,
                    "source": "LAW",
                    "type": "template"
                })
        
        return {"workflows": workflows, "count": len(workflows)}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list workflows: {str(e)}")


@router.get("/workflows/{workflow_name}")
async def get_workflow(workflow_name: str):
    """Get workflow definition by name."""
    try:
        laws = load_laws()
        
        # Try file first
        wf_path = os.path.join(CONFIG_ROOT, "registry", "workflows", f"{workflow_name}.json")
        if os.path.exists(wf_path):
            with open(wf_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        # Try LAW templates
        template = laws.get("workflow_templates", {}).get(workflow_name)
        if template:
            return template
        
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_name}' not found")
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load workflow: {str(e)}")


@router.get("/execution/{execution_id}")
async def get_execution_status(execution_id: str):
    """Get status of a workflow or agent execution."""
    try:
        from kernel.state import state
        
        # Check active executions
        if execution_id in state.execution_managers:
            manager = state.execution_managers[execution_id]
            return {
                "execution_id": execution_id,
                "status": "running",
                "agent": getattr(manager, 'agent_name', 'unknown'),
                "task": getattr(manager, 'task', 'unknown'),
                "started_at": manager.metadata.get("started_at") if hasattr(manager, 'metadata') else None
            }
        
        # Check finished pipelines
        for pipeline in state.finished_pipelines:
            if pipeline.get("execution_id") == execution_id:
                return {
                    "execution_id": execution_id,
                    "status": "completed",
                    "result": pipeline
                }
        
        return {"execution_id": execution_id, "status": "not_found"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get execution status: {str(e)}")
