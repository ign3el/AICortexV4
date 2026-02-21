"""
Agentic Cortex - Agent Memory System
Provides agents with access to their own execution history for learning
"""

from typing import Dict, List, Any, Optional
import json
import os
from datetime import datetime, timedelta

class AgentMemory:
    """
    Manages agent-specific execution history and learning.
    Each agent has access to its own past executions.
    """
    
    def __init__(self, audit_log_path: str, max_entries: int = 50):
        """
        Initialize agent memory system.
        
        Args:
            audit_log_path: Path to audit.jsonl file
            max_entries: Maximum number of past executions to include
        """
        self.audit_log_path = audit_log_path
        self.max_entries = max_entries
    
    def get_agent_history(self, agent_name: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Retrieve execution history for a specific agent.
        
        Args:
            agent_name: Name of the agent
            limit: Maximum number of entries to return (defaults to max_entries)
            
        Returns:
            List of past executions for this agent
        """
        if limit is None:
            limit = self.max_entries
        
        if not os.path.exists(self.audit_log_path):
            return []
        
        agent_executions = []
        
        try:
            with open(self.audit_log_path, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        
                        # Only include completion entries for this specific agent
                        if (entry.get('type') == 'agent_completion' and 
                            entry.get('agent') == agent_name):
                            agent_executions.append(entry)
                    except json.JSONDecodeError:
                        continue
            
            # Return most recent entries first
            return agent_executions[-limit:]
        
        except Exception as e:
            print(f"Error reading agent history: {e}")
            return []
    
    def format_history_for_ai(self, agent_name: str, limit: Optional[int] = None) -> str:
        """
        Format agent history as a prompt for AI.
        
        Args:
            agent_name: Name of the agent
            limit: Maximum number of entries to include
            
        Returns:
            Formatted history string for AI prompt
        """
        history = self.get_agent_history(agent_name, limit)
        
        if not history:
            return "No previous executions found. This is your first task."
        
        # Reverse to show NEWEST FIRST (High Visibility)
        history.reverse()
        formatted = f"PAST EXECUTIONS ({len(history)} most recent, Newest First):\n\n"
        
        for i, entry in enumerate(history, 1):
            timestamp = entry.get('timestamp', 'Unknown')
            task = entry.get('result', 'Unknown task')
            status = entry.get('status', 'unknown')
            # Piggyback Tags
            tags = entry.get('tags', [])
            files_changed = entry.get('files_changed', [])
            errors = entry.get('errors', [])
            warnings = entry.get('warnings', [])
            execution_time = entry.get('execution_time_ms', 0)
            
            formatted += f"Execution #{i} ({timestamp}):\n"
            if i == 1:
                formatted += "  🔥 [MOST RECENT]\n"
            
            formatted += f"  Task: {task}\n"
            formatted += f"  Status: {status}\n"
            
            if tags:
                formatted += f"  Tags: {', '.join(tags)}\n"

            if files_changed:
                formatted += f"  Files Modified: {', '.join(files_changed)}\n"
            
            if errors:
                formatted += f"  Errors: {'; '.join(errors)}\n"
            
            if warnings:
                formatted += f"  Warnings: {'; '.join(warnings)}\n"
            
            formatted += f"  Execution Time: {execution_time}ms\n"
            formatted += "\n"
        
        return formatted
    
    def extract_learnings(self, agent_name: str) -> Dict[str, Any]:
        """
        Extract key learnings from agent history.
        
        Args:
            agent_name: Name of the agent
            
        Returns:
            Dict with extracted patterns and learnings
        """
        history = self.get_agent_history(agent_name)
        
        learnings = {
            "total_executions": len(history),
            "success_rate": 0.0,
            "common_errors": [],
            "common_warnings": [],
            "average_execution_time_ms": 0,
            "frequently_modified_files": []
        }
        
        if not history:
            return learnings
        
        # Calculate success rate
        successes = sum(1 for e in history if e.get('status') == 'success')
        learnings["success_rate"] = (successes / len(history)) * 100
        
        # Collect errors and warnings
        all_errors = []
        all_warnings = []
        all_files = []
        execution_times = []
        
        for entry in history:
            all_errors.extend(entry.get('errors', []))
            all_warnings.extend(entry.get('warnings', []))
            all_files.extend(entry.get('files_changed', []))
            
            exec_time = entry.get('execution_time_ms', 0)
            if exec_time > 0:
                execution_times.append(exec_time)
        
        # Find common patterns
        from collections import Counter
        
        if all_errors:
            error_counts = Counter(all_errors)
            learnings["common_errors"] = [e for e, _ in error_counts.most_common(5)]
        
        if all_warnings:
            warning_counts = Counter(all_warnings)
            learnings["common_warnings"] = [w for w, _ in warning_counts.most_common(5)]
        
        if all_files:
            file_counts = Counter(all_files)
            learnings["frequently_modified_files"] = [f for f, _ in file_counts.most_common(10)]
        
        if execution_times:
            learnings["average_execution_time_ms"] = sum(execution_times) // len(execution_times)
        
        return learnings

class KnowledgeBase:
    """
    Manages GLOBAL static project knowledge/documentation (The Textbook).
    Simple file-based retrieval system located in CORTEX_HOME/data/knowledge.
    """
    def __init__(self, knowledge_dir: str):
        self.knowledge_dir = knowledge_dir
        if not os.path.exists(self.knowledge_dir):
            try:
                os.makedirs(self.knowledge_dir, exist_ok=True)
            except: pass

    def search(self, query: str, limit: int = 3) -> List[str]:
        """
        Simple keyword search across knowledge files.
        """
        results = []
        if not os.path.exists(self.knowledge_dir):
            return []
            
        # If query is too short, return index or important docs
        if len(query) < 3:
            return []

        query_terms = query.lower().split()
        
        for filename in os.listdir(self.knowledge_dir):
            if not filename.endswith(".md") and not filename.endswith(".txt"):
                continue
                
            filepath = os.path.join(self.knowledge_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Simple Scoring: Count keyword matches
                score = 0
                content_lower = content.lower()
                for term in query_terms:
                    score += content_lower.count(term)
                
                # Bonus for title match
                if any(term in filename.lower() for term in query_terms):
                    score += 5
                
                if score > 0:
                    results.append((score, f"--- DOC: {filename} ---\n{content}\n"))
            except:
                continue
        
        # Sort by score desc
        results.sort(key=lambda x: x[0], reverse=True)
        return [r[1] for r in results[:limit]]

    def add_document(self, title: str, content: str):
        """Add a new document to the knowledge base."""
        filename = f"{title.lower().replace(' ', '_')}.md"
        filepath = os.path.join(self.knowledge_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

# Update AgentMemory to include KnowledgeBase
class AgentMemoryWithKB(AgentMemory):
    def __init__(self, audit_log_path: str, max_entries: int = 50):
        super().__init__(audit_log_path, max_entries)
        
        # Resolve Global Knowledge Dir relative to audit log
        # Audit log is usually: CORTEX_HOME/data/audit.jsonl
        # We want: CORTEX_HOME/memory
        
        data_dir = os.path.dirname(audit_log_path)     # .../brain
        cortex_home = os.path.dirname(data_dir)        # .../AICortexV4
        
        # Prefer CORTEX_HOME/brain/standards (V4.0 unified), fallback to legacy paths
        brain_dir = os.path.join(cortex_home, "brain")
        standards_dir = os.path.join(brain_dir, "standards")
        
        if os.path.exists(standards_dir):
            self.kb_dir = standards_dir
        elif os.path.exists(os.path.join(cortex_home, "memory")):
            # Legacy fallback: use old memory folder if it still exists
            self.kb_dir = os.path.join(cortex_home, "memory")
        else:
            # Fallback if both missing: use data/knowledge
            self.kb_dir = os.path.join(os.path.dirname(cortex_home), "data", "knowledge")
            
        self.kb = KnowledgeBase(self.kb_dir)
    
    def get_knowledge_context(self, task: str) -> str:
        """Retrieve relevant knowledge for the task."""
        docs = self.kb.search(task)
        if not docs:
            return ""
        return "\\n=== 📚 GLOBAL KNOWLEDGE BASE ===\\n" + "\\n".join(docs) + "\\n==============================\\n"

