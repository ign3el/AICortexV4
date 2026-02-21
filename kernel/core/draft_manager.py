"""
Sovereign Draft Manager
Handles storage of 'Draft' plans during PLAN mode.
When user approves ('Ship it'), the draft is retrieved and executed.
"""

import logging
import json
from datetime import datetime
from typing import Optional, Dict, Any

from kernel.core.transaction_manager import get_transaction_manager

logger = logging.getLogger("Kernel.DraftManager")

class DraftManager:
    """Manages draft plans and user intents for deferred execution."""
    
    def __init__(self):
        self.tx_mgr = get_transaction_manager()
        
    def save_draft(self, session_id: str, content: str, role: str = "assistant"):
        """Save a draft message or plan."""
        key = f"draft:{session_id}"
        data = {
            "content": content,
            "role": role,
            "timestamp": datetime.now().isoformat()
        }
        self.tx_mgr.set_state(key, data)
        logger.info(f"📝 Draft saved for session {session_id}")

    def get_draft(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve the pending draft."""
        key = f"draft:{session_id}"
        return self.tx_mgr.get_state(key)

    def clear_draft(self, session_id: str):
        """Clear partial drafts after execution or rejection."""
        # Note: TransactionManager KV store doesn't have delete exposed yet, 
        # so we overwrite with None or expiry.
        key = f"draft:{session_id}"
        self.tx_mgr.set_state(key, None)

_draft_mgr = DraftManager()

def get_draft_manager():
    return _draft_mgr
