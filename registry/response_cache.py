"""
Response Cache System - Tier 1 Improvement
Caches identical task outputs for 24 hours to reduce costs
"""

import hashlib
import json
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

class ResponseCache:
    """
    LRU cache for agent task responses.
    Dramatically reduces cost by avoiding duplicate task processing.
    """
    
    def __init__(self, cache_dir: str = "logs/cache", max_age_hours: int = 24):
        """
        Initialize response cache.
        
        Args:
            cache_dir: Directory to store cache files
            max_age_hours: Maximum age of cached responses (default 24h)
        """
        self.cache_dir = cache_dir
        self.max_age_hours = max_age_hours
        self.cache_index = {}  # In-memory index for fast lookup
        self.total_lookups = 0 # V4.2 Metrics
        self.total_hits = 0    # V4.2 Metrics
        
        # Create cache directory if needed
        os.makedirs(cache_dir, exist_ok=True)
        self._load_cache_index()
    
    def _get_cache_key(self, task: str, agent: str, context_params: Dict[str, Any]) -> str:
        """
        Generate cache key from task + agent + relevant context.
        Hashes code_content separately for performance.
        """
        code_content = context_params.get("code_content", "")
        code_content_hash = hashlib.sha256(code_content.encode()).hexdigest()

        context_hash = {
            "complexity": context_params.get("complexity"),
            "workflow": context_params.get("workflow"),
            "model_preference": context_params.get("model_preference"),
            "keywords": sorted(context_params.get("keywords", [])),
            "code_content_hash": code_content_hash
        }
        
        # Create hash
        cache_str = f"{task}|{agent}|{json.dumps(context_hash, sort_keys=True)}"
        return hashlib.sha256(cache_str.encode()).hexdigest()
    
    def get(self, task: str, agent: str, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached result if valid (not expired).
        
        Args:
            task: Task description
            agent: Agent name
            context: Task context parameters
            
            
        Returns:
            Cached result or None if not found/expired
        """
        self.total_lookups += 1
        cache_key = self._get_cache_key(task, agent, context)
        
        # Check in-memory index first
        if cache_key not in self.cache_index:
            return None
        
        cache_entry = self.cache_index[cache_key]
        
        # Check if expired
        created_at = datetime.fromisoformat(cache_entry["timestamp"])
        age_hours = (datetime.now() - created_at).total_seconds() / 3600
        
        if age_hours > self.max_age_hours:
            # Delete expired cache
            self._delete_cache_entry(cache_key)
            return None
        
        # Return cached result
        self.total_hits += 1
        return cache_entry["result"]
    
    def set(self, task: str, agent: str, context: Dict[str, Any], result: Dict[str, Any]) -> None:
        """
        Store task result in cache.
        
        Args:
            task: Task description
            agent: Agent name
            context: Task context
            result: Agent execution result
        """
        cache_key = self._get_cache_key(task, agent, context)
        
        # Extract token usage for metrics
        data = result.get("data", {})
        tokens = data.get("tokens_used", 0)
        if isinstance(tokens, dict):
            tokens = tokens.get("total", 0)
        
        # Create cache entry
        cache_entry = {
            "cache_key": cache_key,
            "task": task,
            "agent": agent,
            "timestamp": datetime.now().isoformat(),
            "result": result,
            "tokens_saved": int(tokens) if tokens else 0
        }
        
        # Store in memory
        self.cache_index[cache_key] = cache_entry
        
        # Persist to disk
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        with open(cache_file, 'w') as f:
            json.dump(cache_entry, f)
    
    def _load_cache_index(self) -> None:
        """Load cache index from disk on startup."""
        for filename in os.listdir(self.cache_dir):
            if filename.endswith(".json"):
                filepath = os.path.join(self.cache_dir, filename)
                try:
                    with open(filepath, 'r') as f:
                        entry = json.load(f)
                        self.cache_index[entry["cache_key"]] = entry
                except Exception as e:
                    print(f"Warning: Could not load cache entry {filename}: {e}")
    
    def _delete_cache_entry(self, cache_key: str) -> None:
        """Delete expired cache entry."""
        if cache_key in self.cache_index:
            del self.cache_index[cache_key]
            cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
            if os.path.exists(cache_file):
                os.remove(cache_file)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics aligned with dashboard expectations.
        """
        total_entries = len(self.cache_index)
        total_tokens_saved = sum(
            entry.get("tokens_saved", 0) for entry in self.cache_index.values()
        )
        
        # Hit rate calculation
        hit_rate = 0
        if self.total_lookups > 0:
            hit_rate = int((self.total_hits / self.total_lookups) * 100)
            
        # Assume average cost $0.10 per 1M tokens
        estimated_savings = (total_tokens_saved / 1000000) * 0.10
        
        return {
            "total_lookups": self.total_lookups,
            "total_hits": self.total_hits,
            "hit_rate": hit_rate,
            "disk_cache_size": total_entries,
            "total_tokens_saved": total_tokens_saved,
            "total_cost_saved_usd": round(estimated_savings, 6),
            "cache_size_mb": round(self._get_cache_size_mb(), 2)
        }
    
    def _get_cache_size_mb(self) -> float:
        """Calculate total cache directory size."""
        total_size = 0
        for filename in os.listdir(self.cache_dir):
            filepath = os.path.join(self.cache_dir, filename)
            if os.path.isfile(filepath):
                total_size += os.path.getsize(filepath)
        return total_size / (1024 * 1024)  # Convert to MB
    
    def clear_old_entries(self) -> int:
        """Clear all expired cache entries. Returns count deleted."""
        to_delete = []
        now = datetime.now()
        
        for cache_key, entry in self.cache_index.items():
            created_at = datetime.fromisoformat(entry["timestamp"])
            age_hours = (now - created_at).total_seconds() / 3600
            
            if age_hours > self.max_age_hours:
                to_delete.append(cache_key)
        
        # Delete expired entries
        for cache_key in to_delete:
            self._delete_cache_entry(cache_key)
        
        return len(to_delete)


# Global instance for kernel usage
_cache_instance: Optional[ResponseCache] = None

def get_cache() -> ResponseCache:
    """Get global cache instance (singleton)."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = ResponseCache()
    return _cache_instance
