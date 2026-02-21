import sys
import os
import unittest
from unittest.mock import MagicMock, patch

sys.path.append(r"c:\AICortexV4")

# Mocking env before import
with patch.dict(os.environ, {"CORTEX_HOME": r"c:\AICortexV4"}):
    from kernel.kernel import enforce_permission
    from fastapi import HTTPException

class TestReadOnlyEnforcement(unittest.TestCase):
    
    @patch.dict(os.environ, {"CORTEX_READ_ONLY": "true"})
    def test_write_blocked_when_readonly_true(self):
        print("\nTesting Read-Only ACTIVE (true)...")
        agent_name = "Coder"
        tools = ["write_file"] # Blocked tool
        
        with self.assertRaises(HTTPException) as cm:
            enforce_permission(agent_name, tools)
            
        self.assertEqual(cm.exception.status_code, 403)
        print("✅ Write operation BLOCKED (403).")

    @patch.dict(os.environ, {"CORTEX_READ_ONLY": "false"})
    def test_write_allowed_when_readonly_false(self):
        print("\nTesting Read-Only INACTIVE (false)...")
        # We need to mock load_laws to avoid other errors, but we focus on the early return or pass
        with patch('kernel.kernel.load_laws') as mock_laws:
            mock_laws.return_value = {"agent_registry": {"Coder": {"allowed_tools": ["write_file"]}}}
            agent_name = "Coder"
            tools = ["write_file"]
            
            try:
                enforce_permission(agent_name, tools)
                print("✅ Write operation ALLOWED.")
            except HTTPException:
                self.fail("enforce_permission raised HTTPException unexpectedly!")

if __name__ == '__main__':
    unittest.main()
