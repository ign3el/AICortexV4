"""
Agentic Cortex - Task Models
Structured task definitions for better validation and orchestration
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum

class TaskType(str, Enum):
    """Task type enumeration."""
    FEATURE = "feature"
    BUGFIX = "bugfix"
    REFACTOR = "refactor"
    TEST = "test"
    DOCUMENTATION = "documentation"
    SECURITY = "security"
    PERFORMANCE = "performance"
    ANALYSIS = "analysis"

class Task(BaseModel):
    """
    Structured task definition.
    Replaces simple string tasks with rich metadata.
    """
    description: str = Field(..., description="Human-readable task description")
    type: TaskType = Field(default=TaskType.FEATURE, description="Task category")
    files: List[str] = Field(default_factory=list, description="Files involved in this task")
    tests_required: bool = Field(default=True, description="Whether tests must be run")
    context: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    priority: str = Field(default="normal", description="Task priority: low, normal, high, critical")
    
    class Config:
        use_enum_values = True

class AgentResult(BaseModel):
    """
    Enhanced agent execution result.
    Provides detailed observability for orchestration.
    """
    status: str = Field(..., description="success | failure | partial")
    message: str = Field(..., description="Human-readable result message")
    agent: str = Field(..., description="Agent that executed the task")
    
    # Enhanced metadata
    files_changed: List[str] = Field(default_factory=list, description="Files modified during execution")
    files_created: List[str] = Field(default_factory=list, description="Files created during execution")
    files_deleted: List[str] = Field(default_factory=list, description="Files deleted during execution")
    
    tests_run: bool = Field(default=False, description="Whether tests were executed")
    tests_passed: Optional[int] = Field(default=None, description="Number of tests passed")
    tests_failed: Optional[int] = Field(default=None, description="Number of tests failed")
    
    errors: List[str] = Field(default_factory=list, description="Errors encountered during execution")
    warnings: List[str] = Field(default_factory=list, description="Warnings generated during execution")
    
    handoff_required: bool = Field(default=False, description="Whether task requires handoff to another agent")
    next_agent: Optional[str] = Field(default=None, description="Suggested next agent for handoff")
    
    execution_time_ms: Optional[int] = Field(default=None, description="Execution duration in milliseconds")
    
    # Additional data
    data: Dict[str, Any] = Field(default_factory=dict, description="Agent-specific result data")

# --- PIPELINE MODELS ---

class TaskRequest(BaseModel):
    """
    Request model for the /run/task endpoint.
    Orchestrates the mandatory Quality Pipeline.
    """
    description: str = Field(..., description="What needs to be done")
    is_code_modification: bool = Field(default=False, description="Does this task modify code?")
    files: List[str] = Field(default_factory=list, description="Files targeted for modification")
    
    # Intent Declaration (Mandatory for code tasks)
    allowed_changes: List[str] = Field(default_factory=list, description="Whitelisted behaviors/changes")
    forbidden_changes: List[str] = Field(default_factory=list, description="Explicitly forbidden side-effects")
    
    task_type: TaskType = Field(default=TaskType.FEATURE, description="Category of work")
    context: Dict[str, Any] = Field(default_factory=dict, description="Project context")

class QualityReview(BaseModel):
    """
    Strict schema for the Reviewer pipeline pass.
    """
    logic_bugs: List[str] = Field(default_factory=list, description="Functional errors")
    security_issues: List[str] = Field(default_factory=list, description="Security vulnerabilities")
    edge_cases: List[str] = Field(default_factory=list, description="Missing edge case handling")
    regression_risks: List[str] = Field(default_factory=list, description="Potential regressions")
    spec_violations: List[str] = Field(default_factory=list, description="Deviations from task spec")
    
    approval: bool = Field(..., description="Can this code be merged? True ONLY if all lists are empty.")
    justification: str = Field(..., description="Explanation of the verdict. Required.")
