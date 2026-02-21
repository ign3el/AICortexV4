"""
Agentic Cortex - Base Agent Class
All agents inherit from this base to ensure consistent interface.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any
import logging
import os
import sys

from agent_memory import AgentMemory, AgentMemoryWithKB
try:
    from ai_mcp import AIMCPServer
except ImportError:
    AIMCPServer = None

try:
    from memory_fusion import get_fusion
except ImportError:
    # Handle relative import if called from within agents subpackage
    try:
        from ..memory_fusion import get_fusion
    except ImportError:
        get_fusion = None

logger = logging.getLogger("AgenticCortex.Agent")

class BaseAgent(ABC):
    """Abstract base class for all Agentic Cortex agents."""
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        """
        Initialize the agent.
        
        Args:
            name: Name of the agent
            context: Context provided by the Kernel
        """
        self.name = name
        self.context = context or {}
        self.role = "UNKNOWN"
        self.mode = self.context.get("mode", os.environ.get("CORTEX_MODE", "production"))
        
        # --- AI COMPONENT INIT ---
        self.ai_server = None
        if AIMCPServer and self.mode in ["beta", "production"]:
            try:
                self.ai_server = AIMCPServer()
            except Exception as e:
                logger.error(f"[{self.name}] Failed to initialize AI Server: {e}")
        
        # --- V4.0 UNIFIED BRAIN (Protocols + Skills) ---
        cortex_home = os.environ.get("CORTEX_HOME", "C:\\AICortexV4")
        brain_dir = os.path.join(cortex_home, "brain")
        self.protocols_dir = os.path.join(brain_dir, "protocols")
        self.skills_dir = os.path.join(brain_dir, "skills")
        
        self.base_protocol = self._load_protocol()
        # V5.7 OPTIMIZATION: Lazy Load Skills in run()
        self.equipped_skills = [] 
        
        # Combined expertise for AI prompt (Base only initially)
        self.sme_expertise = self.base_protocol
        # ----------------------------------
        
        self.event_publisher = self.context.get("event_publisher")
        
        # --- UNIFIED BRAIN: Execution History System ---
        self.memory = None
        if AgentMemoryWithKB:
            try:
                # Single source of truth: /brain/execution_history.jsonl
                cortex_home = os.environ.get("CORTEX_HOME", "C:\\AICortexV4")
                brain_dir = os.path.join(cortex_home, "brain")
                audit_path = os.path.join(brain_dir, "execution_history.jsonl")
                
                # Fallback to old paths for backward compatibility (during migration)
                if not os.path.exists(audit_path):
                    # Try old location
                    legacy_path = os.path.join(cortex_home, "data", "audit.jsonl")
                    if os.path.exists(legacy_path):
                        audit_path = legacy_path
                
                self.memory = AgentMemoryWithKB(audit_path)
            except Exception as e:
                pass

    def publish_event(self, event_type: str, data: Dict[str, Any] = None):
        """Publishes an event to the Kernel's event queue."""
        if self.event_publisher:
            # data can include agent_name
            data = data or {}
            if "agent_name" not in data:
                data["agent_name"] = self.name
            self.event_publisher.emit(event_type, data)
        else:
            # Fallback to logging
            pass

    def log(self, message: str, level: str = "INFO"):
        """Legacy logging support."""
        if level == "INFO":
            logger.info(f"[{self.name}] {message}")
        elif level == "WARN":
            logger.warning(f"[{self.name}] {message}")
        elif level == "ERROR":
            logger.error(f"[{self.name}] {message}")

    def _get_relevant_skills(self) -> List[str]:
        """
        Define skill mapping based on Agent Role/Name.
        Hybrid Strategy: Core (Everyone) + Specialized (Role-based).
        """
        # 1. CORE SKILLS (Everyone gets these)
        relevant_folders = ["clean-code"]
        
        # 2. SPECIALIZED SKILLS
        name = self.name.lower()
        role = getattr(self, "role", "UNKNOWN").upper()
        
        # CODER / EXECUTOR
        if "coder" in name or role == "EXECUTOR" or "fixer" in name or "remediator" in name:
            relevant_folders.extend([
                "python-best-practices", 
                "nodejs-best-practices", 
                "react-patterns", 
                "tailwind-patterns", 
                "mysql-patterns", 
                "mssql-patterns"
            ])
            
        # SECURITY / SENTINEL
        if "security" in name or "sentinel" in name or role == "SECURITY":
            relevant_folders.extend(["security-secrets-guard"])
            
        # PERFORMANCE / ARCHITECT
        if "performance" in name or "architect" in name:
            relevant_folders.extend(["performance-heavy"])
            
        return relevant_folders

    def _lazy_load_skills(self):
        """Lazy load skills based on role before execution."""
        # Only load if not already loaded
        if self.equipped_skills:
            return

        self.equipped_skills = []
        self._skills_loaded = []  # Track for forensics
        
        target_folders = self._get_relevant_skills()
        
        if os.path.exists(self.skills_dir):
            for root, dirs, files in os.walk(self.skills_dir):
                # Check if current directory is a relevant folder
                folder_name = os.path.basename(root)
                # Strategy: If root is top-level skills dir, look at subdirs.
                # Actually os.walk traverses everything.
                # We only want to load files if they are inside a relevant folder.
                
                # Simple check: Is any part of the path in the relevant folders list?
                # Normalized path check
                rel_path = os.path.relpath(root, self.skills_dir)
                if rel_path == ".": continue # Skip root directory files if any (usually just folders)
                
                # Check if the top-level folder of this path is in target_folders
                top_level = rel_path.split(os.sep)[0]
                
                if top_level in target_folders:
                     for file in files:
                        if file.endswith(".md"):
                            try:
                                with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                                    self.equipped_skills.append(f.read())
                                    
                                    # V5.6 FORENSICS: Use relative path for clarity
                                    full_rel_path = os.path.relpath(os.path.join(root, file), self.skills_dir)
                                    self._skills_loaded.append(full_rel_path)
                            except Exception as e:
                                self.log(f"Failed to load skill {file}: {e}", "WARN")
        
        # Update SME Expertise
        if self.equipped_skills:
            self.sme_expertise = self.base_protocol
            self.sme_expertise += "\n\n=== EQUIPPED SKILLS ===\n" + "\n".join(self.equipped_skills)

    def _handle_identity_check(self, task: str) -> Dict[str, Any]:
        """
        Fast-path for identity/health checks to avoid expensive AI calls.
        Returns a valid success result if the task is a simple identity check.
        """
        if "identity check" in str(task).lower():
            return {
                "status": "success",
                "message": f"{self.name} Identity Verified",
                "data": {
                    "agent": self.name,
                    "role": self.role,
                    "verdict": "READY",
                    "mode": self.mode,
                    "note": "Fast-path identity verification"
                }
            }
        return None
                
    def _inject_memory(self, prompt: str) -> str:
        """Injects PAST LEARNINGS and GLOBAL KNOWLEDGE into the prompt."""
        if not self.memory:
            return prompt
            
        final_block = ""
        
        try:
            # 1. Epistemic Memory (History/Learnings)
            learnings = self.memory.format_history_for_ai(self.name, limit=5)
            if "No previous executions" not in learnings:
                final_block += f"\\n\\n=== 🧠 PAST LEARNINGS ({self.name}) ===\\n{learnings}\\n==============================\\n"
            
            # 2. Semantic Memory (Knowledge Base)
            # Search based on task description + agent role
            task_desc = self.context.get("task", "")
            if task_desc:
                kb_context = self.memory.get_knowledge_context(f"{self.role} {task_desc}")
                if kb_context:
                    final_block += kb_context

            # 3. Memory Fusion (Cross-Agent Learnings)
            if get_fusion:
                try:
                    fusion = get_fusion()
                    fusion_prompt = fusion.inject_fusion_prompt(self.name, "")
                    if fusion_prompt:
                        final_block += f"\\n\\n=== 🕸️ HIVE MIND: INSIGHTS FROM SIMILAR AGENTS ===\\n{fusion_prompt}\\n==============================\\n"
                except Exception as e:
                    self.log(f"Memory Fusion failed: {e}", "WARN")

            if not final_block:
                return prompt
                
            return prompt + final_block

        except Exception as e:
            self.log(f"Memory Read Failed: {e}", "WARN")
            return prompt

    
    def _read_file_from_context(self, context: Dict[str, Any]) -> str:
        """
        Read file content from disk based on context parameters.
        
        Checks for file_path, target_file, or files (list) in context.
        Falls back to code_content for legacy support.
        
        Args:
            context: Context dictionary with file information
            
        Returns:
            File content as string
            
        Raises:
            FileNotFoundError: If file path is specified but file doesn't exist
        """
        import os
        
        # Try different context keys for file path
        file_path = context.get("file_path") or context.get("target_file")
        
        # Handle files list (take first file)
        if not file_path and "files" in context:
            files = context.get("files", [])
            if files and isinstance(files, list) and files:
                file_path = files[0]
        
        # If file path found, read from disk
        if file_path:
            abs_path = os.path.abspath(file_path)
            self.log(f"Reading file from disk: {abs_path}")
            
            if not os.path.exists(abs_path):
                self.log(f"File not found at: {abs_path}", "ERROR")
                return f"ERROR: File not found: {abs_path}"
            
            try:
                with open(abs_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except PermissionError:
                self.log(f"Permission denied: {abs_path}", "ERROR")
                return f"ERROR: Permission denied access to {abs_path}"
            except Exception as e:
                self.log(f"Error reading file {abs_path}: {e}", "ERROR")
                return f"ERROR: {str(e)}"
        
        # Fallback to legacy code_content
        code_content = context.get("code_content")
        if code_content:
            return code_content
        
        # V5.0 Fallback to bus keys (commonly used by Coder/Fixer)
        if "generated_code" in context:
             return context["generated_code"]
        if "code" in context:
             return context["code"]
        
        return ""

    def _load_protocol(self) -> str:
        """Loads the agent's specific SME protocol from the registry."""
        protocol_path = os.path.join(self.protocols_dir, f"{self.name.lower()}.md")
        if os.path.exists(protocol_path):
            try:
                with open(protocol_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except Exception as e:
                self.log(f"Error loading protocol: {e}", "WARN")
        return f"Protocol for {self.name} not found."

    def _load_skills(self) -> List[str]:
        """Recursive skill loader for V4.3 Sovereign Standard."""
        skills = []
        self._skills_loaded = []  # Track for forensics
        if os.path.exists(self.skills_dir):
            for root, _, files in os.walk(self.skills_dir):
                for file in files:
                    if file.endswith(".md"):
                        try:
                            with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                                skills.append(f.read())
                                # V5.6 FORENSICS: Use relative path for clarity
                                rel_path = os.path.relpath(os.path.join(root, file), self.skills_dir)
                                self._skills_loaded.append(rel_path)
                        except Exception as e:
                            self.log(f"Failed to load skill {file}: {e}", "WARN")
        return skills

    # @abstractmethod
    def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Core execution logic (to be implemented by subclasses)."""
        raise NotImplementedError("Execute method not implemented in subclass")

    async def run(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Wrapper for execute() providing logging and safety."""
        # V5.7 OPTIMIZATION: Ensure skills are loaded
        self._lazy_load_skills()
        
        # In V4.3, we handle execute as a potential coroutine
        import inspect
        import logging
        logger = logging.getLogger("AgenticCortex.Agent")
        
        try:
            if inspect.iscoroutinefunction(self.execute):
                result = await self.execute(task, tools, context)
            else:
                result = self.execute(task, tools, context)
        except Exception as e:
            # V5.9 GLOBAL HARDENING: Catch-all for unhandled agent errors
            logger.error(f"[{self.name}] Unhandled crash in execute(): {e}")
            result = {
                "status": "failure",
                "message": f"Agent crashed with critical error: {str(e)}. System logs contain full traceback.",
                "data": {
                    "model_used": "System (Global Fallback)",
                    "error": str(e)
                },
                "model_name": "System (Global Fallback)"
            }
        
        # V5.6 DEBUG: Log what execute returned
        logger.info(f"[{self.name}] Execute returned: type={type(result)}, keys={list(result.keys()) if isinstance(result, dict) else 'N/A'}, status={result.get('status') if isinstance(result, dict) else 'N/A'}")
        if isinstance(result, dict) and result.get('status') == 'failure':
            logger.error(f"[{self.name}] Execute failed with message: {result.get('message', 'NO MESSAGE')}")
        
        # V5.9 GLOBAL HARDENING: Mandatory Metadata Injection
        if isinstance(result, dict):
            if "data" not in result: result["data"] = {}
            
            # Ensure model_used is present (Audit Requirement)
            current_model = (
                result.get("model_name") or 
                result.get("model") or 
                result["data"].get("model_used")
            )
            
            if not current_model:
                # If the agent succeeded but forgot to say who did it, assume System or infer from meta
                result["data"]["model_used"] = "System (Implicit)"
                result["model_name"] = "System (Implicit)"
                
        # V5.6 Universal Forensic Injection
        if self.ai_server and hasattr(self.ai_server, 'last_metadata') and isinstance(result, dict) and result.get("status") == "success":
            metadata = self.ai_server.last_metadata
            if metadata:
                if "data" not in result: result["data"] = {}
                # Standardize keys for kernel capture
                result["data"]["system_prompt"] = metadata.get("system_prompt")
                # Prefer AI Server truth if available and agent was vague
                if metadata.get("model_id"):
                    result["data"]["model_used"] = metadata.get("model_id")
                    
                result["data"]["ai_response_raw"] = metadata.get("ai_response_raw")
                
        # V5.6 KB/Skills Forensic Tracking
        if isinstance(result, dict) and result.get("status") == "success":
            if "data" not in result: result["data"] = {}
            result["data"]["kb_injected"] = context.get("_kb_injected", [])
            result["data"]["skills_loaded"] = getattr(self, '_skills_loaded', [])
            if "_original_task" in context:
                result["data"]["original_task"] = context["_original_task"]
                
        return result
