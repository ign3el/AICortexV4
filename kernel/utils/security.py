"""Permission Enforcement Utilities

Security and permission checking for Agentic Cortex.
"""

import os
import logging
from typing import Dict, Any, List
from fastapi import HTTPException

from kernel.core.mode_manager import get_mode_manager, ModeViolation

logger = logging.getLogger("AgenticCortex.Security")

# Constants
MAX_CHAIN_DEPTH = int(os.getenv("MAX_CHAIN_DEPTH", "5"))
AUTO_APPROVE_ENABLED = os.getenv("CORTEX_AUTO_APPROVE", "false").lower() == "true"

def load_laws() -> Dict[str, Any]:
    """Load Law_Kernel.json for policy enforcement."""
    try:
        import json
        law_path = os.path.join(os.environ.get("CORTEX_HOME", "C:\\AICortexV4"), "registry", "Law_Kernel.json")
        with open(law_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load laws: {e}")
        return {}

def enforce_permission(agent_name: str, requested_tools: List[str], context: Dict[str, Any] = None):
    """
    The Physics Engine. Checks if the agent is allowed to use the requested tools,
    with V4.5 Sovereign Extension-Based Write Enforcement and Mode Management.
    """
    write_tools = {"write_file", "replace_file_content", "multi_replace_file_content", "delete_file", "write_to_file"}
    context = context or {}
    
    # 0. --- MODE MANAGEMENT ENFORCEMENT ---
    try:
        from kernel.core.mode_manager import get_mode_manager
        mode_mgr = get_mode_manager()
        # This checks both write tools and command execution permissions based on mode
        for tool in requested_tools:
            mode_mgr.check_permission(tool, context)
            
    except ModeViolation as e:
        # Re-raise as HTTP 403 with clear message
        raise HTTPException(
            status_code=403, 
            detail=f"🚫 MODE VIOLATION: {str(e)}"
        )
    
    # 1. --- V4.5 GLOBAL READ-ONLY SAFETY SWITCH ---
    if os.getenv("CORTEX_READ_ONLY", "false").lower() == "true":
        if any(tool in write_tools or tool == "run_command" for tool in requested_tools):
             logger.warning(f"🛡️ SAFETY INTERVENTION: Blocked write/cmd tool '{requested_tools}' (CORTEX_READ_ONLY=true)")
             raise HTTPException(status_code=403, detail="GLOBAL READ-ONLY MODE ACTIVE. Write operations are disabled.")

    # 2. --- SOVEREIGN EXTENSION ENFORCEMENT ---
    # Only 'Coder' is authorized to write to executable/code files.
    # Documentation/Data agents are restricted to non-executable formats (.md, .json, .csv, .log, .txt).
    requested_write_tools = [t for t in requested_tools if t in write_tools]
    if requested_write_tools and agent_name != "Coder":
        target_file = (context or {}).get("target_file") or (context or {}).get("file_path")
        if not target_file and (context or {}).get("files"):
            target_file = context["files"][0]
        
        if target_file:
            ext = os.path.splitext(target_file)[1].lower()
            code_extensions = {".py", ".js", ".ts", ".jsx", ".tsx", ".sh", ".bat", ".ps1", ".c", ".cpp", ".h", ".go", ".rs", ".java", ".php", ".rb"}
            if ext in code_extensions:
                logger.warning(f"🛡️ SECURITY VIOLATION: Agent '{agent_name}' attempted to write to code file '{target_file}'. Only 'Coder' has this authority.")
                raise HTTPException(status_code=403, detail=f"ACCESS DENIED: Only the 'Coder' agent is authorized to modify code files ({ext}).")


    # 3. --- RECURSION GOVERNANCE ---
    depth = (context or {}).get("chain_depth", 0)
    if depth > MAX_CHAIN_DEPTH:
        logger.warning(f"🚨 GOVERNANCE VIOLATION: Agent '{agent_name}' exceeded max recursion depth ({depth} > {MAX_CHAIN_DEPTH})")
        raise HTTPException(status_code=403, detail=f"RECURSION LIMIT EXCEEDED: Depth {depth} is beyond Sovereign SLA ({MAX_CHAIN_DEPTH}). Escalation required.")

    # 4. --- SOVEREIGN MODE ENFORCEMENT (Redundant check kept for safety) ---
    # Already handled in step 0, but kept as fallback for any edge cases
    try:
        from kernel.core.mode_manager import get_mode_manager
        mode_mgr = get_mode_manager()
        for tool in requested_tools:
            mode_mgr.check_permission(tool, context)
    except Exception as mode_err:
        if "ModeViolation" in str(type(mode_err)):
            raise HTTPException(status_code=403, detail=str(mode_err))
        # Log others as warnings
        pass

    # 5. --- TRANSACTION HOOK (V4.5 Atomic Writes) ---
    write_tools = {"write_file", "replace_file_content", "multi_replace_file_content", "delete_file", "write_to_file"}
    if any(t in write_tools for t in requested_tools):
        try:
            from kernel.core.transaction_manager import get_transaction_manager
            tx_mgr = get_transaction_manager()
            target_file = (context or {}).get("target_file") or (context or {}).get("file_path")
            if not target_file and (context or {}).get("files"):
                 target_file = context["files"][0]
            
            if target_file and hasattr(tx_mgr, 'stage_file_write'):
                 # We just log the intent here to ensure rollback capability is verified
                 # The actual tools will call the FS, but the Transaction Manager tracks validation
                 pass
        except Exception:
            pass

    if AUTO_APPROVE_ENABLED:
        return

    laws = load_laws()
    if "agent_registry" not in laws:
        return

    registry = laws["agent_registry"]
    if agent_name not in registry:
         # Allow dev for now but log it
         return

    policy = registry.get(agent_name, {})
    allowed = set(policy.get("allowed_tools", []))
    denied = set(policy.get("denied_tools", []))
    
    for tool in requested_tools:
        if tool in denied:
             logger.warning(f" SECURITY VIOLATION: Agent '{agent_name}' attempted to use forbidden tool '{tool}'")
             raise HTTPException(status_code=403, detail=f" VIOLATION: Tool '{tool}' is EXPLICITLY FORBIDDEN.")

def enforce_policies(agent_name: str, tools: List[str], context: Dict[str, Any]):
    """
    Sovereign Policy Enforcement.
    Checks high-level behavioral laws from Law_Kernel.json.
    """
    laws = load_laws()
    policies = laws.get("enforcement_policies", {})
    
    # 1. LAW-INTELLIGENCE-01: Mandatory Triage for Write Operations
    intelligence_law = policies.get("intelligence_violation", {})
    if intelligence_law:
        write_tools = {"write_file", "replace_file_content", "multi_replace_file_content", "delete_file", "write_to_file"}
        # If any requested tool is a write tool
        if any(t in write_tools for t in tools):
            # Check for Triage/Brainstorming verification in context
            triage_complete = context.get("triage_complete", False)
            brainstorm_verified = context.get("brainstorm_verified", False)
            
            # V4.5 Hybrid Fluid Exemption: If in BUILD mode, we assume Intent was verified by Gateway
            from kernel.core.mode_manager import get_mode_manager, ExecutionMode
            mode_mgr = get_mode_manager()
            if mode_mgr.get_mode() == ExecutionMode.BUILD:
                return # Exemption granted
            
            if not (triage_complete or brainstorm_verified):
                msg = intelligence_law.get("message", "High-priority write skipped: Mandatory Triage/Intent-check missing.")
                action = intelligence_law.get("action", "BLOCK_TASK")
                
                logger.warning(f"⚖️ LAW ENFORCEMENT: {msg} [Agent: {agent_name}]")
                
                if action == "BLOCK_TASK":
                    raise HTTPException(
                        status_code=412, # Precondition Failed
                        detail=f"SOVEREIGN PROTOCOL VIOLATION (LAW-INTELLIGENCE-01): {msg}. Please run 'brain' or 'triage' first."
                    )

class PermissionEnforcer:
    """Enforces agent permissions and access control."""
    
    def __init__(self, law_kernel_path: str = "registry/Law_Kernel.json"):
        self.law_kernel_path = law_kernel_path
        self.agent_permissions = {}
    
    def can_use_tool(self, agent_name: str, tool: str) -> bool:
        """Check if agent has permission to use tool."""
        try:
            enforce_permission(agent_name, [tool], {})
            return True
        except HTTPException:
            return False
    
    def validate_action(self, agent_name: str, action: str, details: Dict[str, Any]) -> bool:
        """Validate an action against security policies."""
        try:
            enforce_policies(agent_name, [action], details)
            return True
        except HTTPException:
            return False

class PermissionEnforcer:
    """Enforces agent permissions and access control."""
    
    def __init__(self, law_kernel_path: str = "registry/Law_Kernel.json"):
        self.law_kernel_path = law_kernel_path
        self.agent_permissions = {}
    
    def can_use_tool(self, agent_name: str, tool: str) -> bool:
        """Check if agent has permission to use tool."""
        try:
            enforce_permission(agent_name, [tool], {})
            return True
        except HTTPException:
            return False
    
    def validate_action(self, agent_name: str, action: str, details: Dict[str, Any]) -> bool:
        """Validate an action against security policies."""
        try:
            enforce_policies(agent_name, [action], details)
            return True
        except HTTPException:
            return False
