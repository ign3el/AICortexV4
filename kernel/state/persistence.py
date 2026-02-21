"""State Persistence Module

Handles saving and loading state to/from disk.
"""

import json
import os
from datetime import datetime
from typing import Dict, Any, Optional

from .manager import state


class StatePersistence:
    """Handles persistence operations for kernel state."""
    
    @staticmethod
    async def save() -> bool:
        """Save state to disk."""
        return await state.save_to_disk()
    
    @staticmethod
    async def load() -> bool:
        """Load state from disk."""
        return await state.load_from_disk()
    
    @staticmethod
    async def reset() -> bool:
        """Factory reset - clear all state."""
        return await state.factory_reset()
