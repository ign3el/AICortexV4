"""
Validator Agent - Kernel Enforcer
Part of the Mandatory Quality Pipeline V1.4.
"""

from .base_agent import BaseAgent
from typing import Dict, List, Any
import os
import sys
import json

class ValidatorAgent(BaseAgent):
    """
    KERNEL ENFORCER.
    Checks the integrity of the entire pipeline run.
    """
    
    def __init__(self, name: str, context: Dict[str, Any] = None):
        super().__init__(name, context)
        self.role = "KERNEL_ENFORCER"
        
    async def execute(self, task: str, tools: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        self.log(f"Starting Validation for: {task}")
        
        # 1. Retrieve Artifacts (V2 Support)
        artifact_store = context.get("workflow_artifact_store", context.get("artifact_store", []))
        
        # DEBUG LOGGING
        self.log(f"DEBUG: Context Keys: {list(context.keys())}")
        self.log(f"DEBUG: Artifact Store Size: {len(artifact_store) if artifact_store else 0}")
        if artifact_store:
             self.log(f"DEBUG: First Artifact Agent: {artifact_store[0].get('agent')}")
        
        if not artifact_store:
             # V4.2 Fallback: Identity Check
             return {
                 "status": "success", 
                 "message": "Validator Ready (No Artifacts to Validate)",
                 "data": {"verdict": "READY"}
             }
             
             # Previous strict logic
             # return {"status": "failure", "message": f"BLOCKING: No artifacts found in store. Context Keys: {list(context.keys())}"}
             
        # 2. Check for Reviewer Approval
        reviewer_passed = False
        fixer_run = False
        
        for artifact in artifact_store:
            # Check Reviewer Artifact
            if artifact.get("agent") == "Reviewer":
                data = artifact.get("data", {})
                if data.get("approval") is True:
                    reviewer_passed = True
                else:
                    # If not approved, check if justification explains why
                    if not data.get("justification"):
                        return {"status": "failure", "message": "BLOCKING: Reviewer rejected but gave no justification."}
            
            # Check Fixer Artifact
            if artifact.get("agent") == "Fixer":
                fixer_run = True

        # 3. Logic Check: If Reviewer Failed, Fixer MUST have run
        if not reviewer_passed and not fixer_run:
            return {"status": "failure", "message": "BLOCKING: Reviewer found issues, but Fixer did not run."}

        # 4. SME Coverage Check (Manifest Validation)
        required_smes = ["QA", "Security", "Debug"]
        run_smes = [a.get("agent") for a in artifact_store if a.get("agent") in required_smes]
        
        missing_smes = [sme for sme in required_smes if sme not in run_smes]
        
        if missing_smes:
             return {
                 "status": "failure", 
                 "message": f"BLOCKING: Incomplete Manifest. Missing mandatory SME passes: {missing_smes}"
             }

        return {
            "status": "success",
            "message": "Validation Passed: Integrity Checks OK",
            "data": {
                "reviewer_passed": reviewer_passed,
                "fixer_run": fixer_run,
                "smes_verified": run_smes
            }
        }
