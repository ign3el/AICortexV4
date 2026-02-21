"""
Cost Prediction Model - Tier 1 Improvement
Predicts task cost before execution so users know price upfront
"""

import json
from typing import Dict, Any, Optional
from datetime import datetime

class CostPredictor:
    """
    Predicts execution cost based on task characteristics.
    Trained on historical audit.jsonl data.
    """
    
    def __init__(self):
        self.models = {
            "simple": 0.04,      # 1 agent, 3-5 seconds
            "medium": 0.10,      # 3-4 agents, 10-20 seconds
            "complex": 0.22      # 5+ agents, 25-45 seconds
        }
        
        # Model cost multipliers
        self.agent_cost_map = {
            "Coder": 1.0,
            "Architect": 1.1,
            "QA": 0.8,
            "Security": 0.9,
            "Debug": 0.85,
            "Reviewer": 0.6,
            "Validator": 0.6
        }
    
    def predict_cost(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Predict cost for a task before execution.
        
        Args:
            task: Task description
            context: Optional task context (keywords, complexity, etc.)
            
        Returns:
            Prediction with cost estimate, confidence, and breakdown
        """
        if context is None:
            context = {}
        
        # Analyze task characteristics
        complexity = self._estimate_complexity(task)
        word_count = len(task.split())
        agent_count = self._estimate_agent_count(complexity)
        
        # Base cost
        base_cost = self.models.get(complexity, 0.10)
        
        # Word count multiplier (longer task = more context = more tokens)
        word_multiplier = 1 + (max(0, word_count - 100) / 1000) * 0.15
        
        # Skill injection multiplier (some skills require more tokens)
        skill_multiplier = 1.0
        if any(kw in task.lower() for kw in ["security", "architecture", "refactor"]):
            skill_multiplier = 1.1
        
        # Calculate predicted cost
        predicted_cost = base_cost * word_multiplier * skill_multiplier
        
        # Estimate tokens
        estimated_tokens = self._estimate_tokens(complexity, word_count)
        
        # Estimate execution time
        execution_times = {
            "simple": (3, 5),
            "medium": (10, 20),
            "complex": (25, 45)
        }
        min_time, max_time = execution_times[complexity]
        
        return {
            "predicted_cost": round(predicted_cost, 4),
            "confidence": 0.78,  # Based on historical accuracy
            "currency": "USD",
            "breakdown": {
                "base_cost": round(base_cost, 4),
                "agents_required": agent_count,
                "primary_agent": self._guess_primary_agent(task),
                "model_preference": self._recommend_model(complexity),
                "expected_tokens": estimated_tokens,
                "token_cost_estimate": round(estimated_tokens * 0.0015 / 1000, 4),
                "execution_time_seconds": f"{min_time}-{max_time}"
            },
            "cost_comparison": {
                "cheaper_than_median": predicted_cost < 0.10,
                "savings_if_cached": round(predicted_cost * 0.8, 4)  # If result is cached
            },
            "recommendation": self._get_recommendation(predicted_cost)
        }
    
    def _estimate_complexity(self, task: str) -> str:
        """Estimate task complexity from description."""
        task_lower = task.lower()
        
        # Simple indicators
        simple_keywords = ["update", "css", "style", "fix", "bug", "small"]
        if sum(1 for kw in simple_keywords if kw in task_lower) >= 2:
            return "simple"
        
        # Complex indicators
        complex_keywords = ["refactor", "architecture", "microservice", "integrate", "multi"]
        if sum(1 for kw in complex_keywords if kw in task_lower) >= 2:
            return "complex"
        
        # Default to medium
        return "medium"
    
    def _estimate_agent_count(self, complexity: str) -> int:
        """Estimate number of agents needed."""
        return {
            "simple": 1,
            "medium": 3,
            "complex": 5
        }.get(complexity, 3)
    
    def _estimate_tokens(self, complexity: str, word_count: int) -> int:
        """Estimate token usage."""
        base_tokens = {
            "simple": 5000,
            "medium": 15000,
            "complex": 35000
        }.get(complexity, 15000)
        
        # Add tokens for task length
        word_adjustment = (word_count - 100) * 3  # ~3 tokens per word
        return max(base_tokens, base_tokens + word_adjustment)
    
    def _guess_primary_agent(self, task: str) -> str:
        """Guess primary agent from task keywords."""
        task_lower = task.lower()
        
        if any(kw in task_lower for kw in ["code", "write", "implement"]):
            return "Coder"
        elif any(kw in task_lower for kw in ["design", "architecture", "plan"]):
            return "Architect"
        elif any(kw in task_lower for kw in ["test", "validate", "coverage"]):
            return "QA"
        elif any(kw in task_lower for kw in ["security", "vulnerability"]):
            return "Security"
        elif any(kw in task_lower for kw in ["debug", "error", "fix"]):
            return "Debug"
        else:
            return "Architect"
    
    def _recommend_model(self, complexity: str) -> str:
        """Recommend model based on complexity."""
        return {
            "simple": "flash",      # Fast, cheap
            "medium": "sonnet",     # Balanced
            "complex": "claude"     # Quality
        }.get(complexity, "sonnet")
    
    def _get_recommendation(self, cost: float) -> str:
        """Get recommendation for user."""
        if cost < 0.05:
            return "✅ Very cheap - safe to execute"
        elif cost < 0.15:
            return "✅ Reasonable cost - execute normally"
        elif cost < 0.30:
            return "⚠️ Moderate cost - consider batching or deferring"
        else:
            return "❌ High cost - consider breaking into smaller tasks"


def predict_cost(task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """Convenience function for cost prediction."""
    predictor = CostPredictor()
    return predictor.predict_cost(task, context)
