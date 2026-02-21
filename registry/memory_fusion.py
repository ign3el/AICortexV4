"""
Memory Fusion System - Cross-Agent Learning
Agents learn from similar agents' successes
"""

from typing import List, Dict, Any, Optional
import json
import os

class MemoryFusion:
    """
    Share successful strategies across similar agents.
    When a Coder succeeds, other code-generation agents learn from it.
    """
    
    def __init__(self, audit_log_path: str = "logs/audit.jsonl"):
        """Initialize memory fusion system."""
        self.audit_log_path = audit_log_path
        
        # Define agent categories (agents that can learn from each other)
        self.agent_categories = {
            "execution": ["Coder", "Fixer", "Remediator", "Integration"],
            "validation": ["QA", "TestValidator", "Validator", "FormatChecker"],
            "analysis": ["Architect", "Debug", "Research", "Risk"],
            "security": ["Security", "SecurityBasic", "DependencyGuard"],
            "optimization": ["Performance", "Optimizer", "Analytics"],
        }
    
    def get_cross_agent_learnings(self, agent_name: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Get successful patterns from SIMILAR agents.
        
        Args:
            agent_name: Target agent
            limit: Maximum number of learnings to return
            
        Returns:
            List of successful strategies from similar agents
        """
        # Find agent category
        agent_category = self._find_agent_category(agent_name)
        if not agent_category:
            return []
        
        # Get similar agents in same category
        similar_agents = self.agent_categories.get(agent_category, [])
        
        # Collect successful executions from similar agents
        learnings = []
        
        for similar_agent in similar_agents:
            if similar_agent == agent_name:
                continue  # Skip self
            
            # Get successful executions from this agent
            successes = self._get_agent_successes(similar_agent, limit=3)
            learnings.extend(successes)
        
        # Sort by recency and take top N
        learnings.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return learnings[:limit]
    
    def inject_fusion_prompt(self, agent_name: str, base_prompt: str) -> str:
        """
        Inject cross-agent learnings into agent prompt.
        
        Args:
            agent_name: Target agent
            base_prompt: Original agent prompt
            
        Returns:
            Enhanced prompt with cross-agent insights
        """
        learnings = self.get_cross_agent_learnings(agent_name, limit=3)
        
        if not learnings:
            return base_prompt
        
        # Build fusion section
        fusion_section = "\n## INSIGHTS FROM SIMILAR AGENTS:\n\n"
        fusion_section += "The following strategies worked well for agents in your category:\n\n"
        
        for i, learning in enumerate(learnings, 1):
            agent = learning.get("agent", "Unknown")
            task = learning.get("task", "Unknown task")
            key_insight = learning.get("key_insight", "No specific insight")
            
            fusion_section += f"{i}. From {agent} (similar role):\n"
            fusion_section += f"   Task: {str(task)[:100]}...\n"
            fusion_section += f"   Success Key: {key_insight}\n\n"
        
        # Append to base prompt
        return base_prompt + fusion_section
    
    def _find_agent_category(self, agent_name: str) -> Optional[str]:
        """Find which category an agent belongs to."""
        for category, agents in self.agent_categories.items():
            if agent_name in agents:
                return category
        return None
    
    def _get_agent_successes(self, agent_name: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get successful executions for an agent.
        
        Args:
            agent_name: Agent name
            limit: Maximum executions to return
            
        Returns:
            List of successful execution records
        """
        if not os.path.exists(self.audit_log_path):
            return []
        
        successes = []
        
        try:
            with open(self.audit_log_path, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        
                        # Match agent and success status
                        if (entry.get("agent") == agent_name and 
                            entry.get("status") in ["success", "completed", "SUCCESS"]):
                            
                            # Extract useful information
                            learning = {
                                "agent": agent_name,
                                "task": str(entry.get("task", entry.get("request_payload", {}).get("task", "")))[:200],
                                "timestamp": entry.get("timestamp", ""),
                                "execution_time": entry.get("execution_time_ms", 0),
                                "tokens_used": entry.get("tokens_used", 0),
                                "key_insight": self._extract_insight(entry)
                            }
                            successes.append(learning)
                    except json.JSONDecodeError:
                        continue
            
            # Return most recent successes
            successes.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
            return successes[:limit]
        
        except Exception as e:
            print(f"Error reading agent successes: {e}")
            return []
    
    def _extract_insight(self, entry: Dict[str, Any]) -> str:
        """Extract key insight from execution entry."""
        # Try to find a meaningful insight from the data
        if "findings" in entry:
            findings = entry["findings"]
            if isinstance(findings, list) and findings:
                return findings[0].get("description", "Task completed successfully")[:150]
        
        if "data" in entry:
            data = entry["data"]
            if isinstance(data, dict) and "key" in data:
                return str(data["key"])[:150]
        
        return "Similar task executed successfully"
    
    def get_fusion_stats(self) -> Dict[str, Any]:
        """Get statistics on memory fusion effectiveness."""
        # Count total agents with learnable patterns
        total_agents = sum(len(agents) for agents in self.agent_categories.values())
        
        return {
            "total_agent_categories": len(self.agent_categories),
            "total_agents_with_fusion": total_agents,
            "fusion_enabled": True,
            "benefit": "Agents learn from similar agents' successes, improving solution quality"
        }


def get_fusion() -> MemoryFusion:
    """Get global memory fusion instance."""
    return MemoryFusion()
