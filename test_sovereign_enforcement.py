import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# Add project root to path
sys.path.append(r"c:\AICortexV4")

# Mocking before import because kernel.py has side effects (imports, logging setup)
with patch.dict(os.environ, {"CORTEX_HOME": r"c:\AICortexV4"}):
    from kernel.kernel import enforce_policies
    from fastapi import HTTPException

class TestSovereignEnforcement(unittest.TestCase):
    
    @patch('kernel.kernel.load_laws')
    def test_law_intelligence_01_violation(self, mock_load_laws):
        # Setup Mock Laws
        mock_load_laws.return_value = {
            "enforcement_policies": {
                "intelligence_violation": {
                    "action": "BLOCK_TASK",
                    "message": "High-priority write skipped: Mandatory Triage/Intent-check missing."
                }
            }
        }
        
        agent_name = "Coder"
        tools = ["write_file"] # WRITE TOOL
        context = {"triage_complete": False} # NO TRIAGE
        
        print("\nTesting Violation (Expect 412)...")
        with self.assertRaises(HTTPException) as cm:
            enforce_policies(agent_name, tools, context)
            
        self.assertEqual(cm.exception.status_code, 412)
        print("✅ Correctly BLOCKED write operation without triage.")

    @patch('kernel.kernel.load_laws')
    def test_law_intelligence_01_compliance(self, mock_load_laws):
        # Setup Mock Laws
        mock_load_laws.return_value = {
            "enforcement_policies": {
                "intelligence_violation": {
                    "action": "BLOCK_TASK"
                }
            }
        }
        
        agent_name = "Coder"
        tools = ["write_file"] 
        context = {"triage_complete": True} # TRIAGE COMPLETE
        
        print("\nTesting Compliance (Expect Success)...")
        try:
            enforce_policies(agent_name, tools, context)
            print("✅ Correctly ALLOWED write operation with triage.")
        except HTTPException:
            self.fail("enforce_policies raised HTTPException unexpectedly!")

if __name__ == '__main__':
    unittest.main()
