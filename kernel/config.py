"""
Agentic Cortex Kernel Configuration
====================================

This module contains all global configuration, constants, and directory paths
extracted from kernel.py for centralized management.

Environment Variables:
- CORTEX_HOME: Base directory for all cortex data (default: project root)
- CORTEX_PORT: HTTP server port (default: 8888)
- CORTEX_MODE: Operating mode - 'production' or 'development' (default: production)
- CORTEX_AUTO_APPROVE: Enable auto-approval of agent actions (default: false)
- CORTEX_READ_ONLY: Global read-only safety switch (default: false)
- MAX_CHAIN_DEPTH: Maximum recursion depth for agent chains (default: 2)

API Keys (loaded from .env):
- OPENROUTER_API_KEY: OpenRouter API key
- OPENROUTER_BASE_URL: OpenRouter base URL (default: https://openrouter.ai/api/v1)
- HUGGINGFACE_API_KEY: HuggingFace API key
- HUGGINGFACE_BASE_URL: HuggingFace base URL (default: https://router.huggingface.co/v1)
- ANTHROPIC_API_KEY: Anthropic API key
- GEMINI_API_KEY: Google Gemini API key
"""

import os
from pathlib import Path
from typing import Dict, Any, List

# =============================================================================
# VERSION & IDENTIFICATION
# =============================================================================

KERNEL_VERSION = "V4.3 Sovereign"
KERNEL_TITLE = "Agentic Cortex Kernel"

# =============================================================================
# DIRECTORY PATHS (Built from CORTEX_HOME)
# =============================================================================

# Base directory - can be overridden via CORTEX_HOME environment variable
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HOME_DIR = os.getenv("CORTEX_HOME", PROJECT_ROOT)

# Core directories
LOGS_DIR = os.path.join(HOME_DIR, "logs")
REGISTRY_DIR = os.path.join(HOME_DIR, "registry")
BRAIN_DIR = os.path.join(HOME_DIR, "brain")  # V4.0 Unified Brain
STAGING_DIR = os.path.join(HOME_DIR, "staging")
WORKFLOWS_DIR = os.path.join(REGISTRY_DIR, "workflows")
THREADS_DIR = os.path.join(BRAIN_DIR, "threads")
DASHBOARD_DIST = os.path.join(HOME_DIR, "dashboard", "dist")

# File paths
LAW_FILE = os.path.join(REGISTRY_DIR, "Law_Kernel.json")
AUDIT_LOG = os.path.join(BRAIN_DIR, "execution_history.jsonl")
STATE_FILE = os.path.join(HOME_DIR, "logs", "cortex_state.json")
PULSE_FILE = os.path.join(BRAIN_DIR, "pulse.json")
SERVICE_LOG_PATH = os.path.join(LOGS_DIR, "service.log")

# =============================================================================
# FEATURE FLAGS & SAFETY SWITCHES
# =============================================================================

# Auto-approval mode - allows agents to execute without manual approval
AUTO_APPROVE_ENABLED = os.getenv("CORTEX_AUTO_APPROVE", "false").lower() == "true"

# Global read-only safety switch - blocks all write operations when enabled
CORTEX_READ_ONLY = os.getenv("CORTEX_READ_ONLY", "false").lower() == "true"

# Operating mode - affects logging and behavior
CORTEX_MODE = os.getenv("CORTEX_MODE", "production")

# =============================================================================
# TIMEOUTS & LIMITS
# =============================================================================

# Step execution timeout in seconds (default: 5 minutes)
DEFAULT_STEP_TIMEOUT = 300

# Maximum wall-clock time for agent execution in seconds (Sovereign Governor SLA)
MAX_AGENT_WALL_TIME = 60.0

# Maximum recursion depth for agent chains (Unbounded Recursion Cap)
MAX_CHAIN_DEPTH = int(os.getenv("MAX_CHAIN_DEPTH", "2"))

# Maximum workflow steps before loop detection
MAX_WORKFLOW_STEPS = 100

# HTTP server port
CORTEX_PORT = int(os.getenv("CORTEX_PORT", "8888"))

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

# Log file rotation settings
LOG_MAX_BYTES = 5 * 1024 * 1024  # 5MB
LOG_BACKUP_COUNT = 3
LOG_ENCODING = 'utf-8'

# SSE (Server-Sent Events) logging
SSE_LOG_ENABLED = True

# =============================================================================
# CONCURRENCY & THREADING
# =============================================================================

# Thread pool executor settings
THREAD_POOL_MAX_WORKERS = 32

# State management limits
MAX_FINISHED_PIPELINES = 100
MAX_API_LOG_ENTRIES = 5000
MAX_AGENT_METRICS_HISTORY = 100
MAX_ARTIFACTS_PER_PIPELINE = 50

# Debounce settings
SAVE_DEBOUNCE_SECONDS = 5

# =============================================================================
# RENDERING & UI
# =============================================================================

# Event rendering debounce (max 2 renders per second for noisy events)
RENDER_DEBOUNCE_SECONDS = 0.5

# Maximum characters for task display in logs
MAX_TASK_LOG_LENGTH = 50

# Maximum characters for request payload logging
MAX_PAYLOAD_LOG_LENGTH = 2000

# String truncation default length
DEFAULT_TRUNCATE_LENGTH = 1000

# =============================================================================
# CACHE SETTINGS
# =============================================================================

# Workflow cache settings
WORKFLOW_CACHE_ENABLED = True

# Response cache settings
RESPONSE_CACHE_ENABLED = True

# Batching settings
BATCH_MODE_ENABLED = True
BATCH_COLLECTION_TIMEOUT = 120.0  # seconds

# Audit cache
AUDIT_CACHE_SIZE = 50
AUDIT_CACHE_RECENT_LIMIT = 10

# =============================================================================
# HOT-RELOAD MONITORING
# =============================================================================

# Scheduler interval in seconds
SCHEDULER_INTERVAL_SECONDS = 5

# Heartbeat interval (logs every N minutes)
HEARTBEAT_LOG_INTERVAL_MINUTES = 30

# =============================================================================
# API & TELEMETRY
# =============================================================================

# Request count tracking
GLOBAL_REQUEST_COUNTS = {"gemini": 0, "sonnet": 0, "flash": 0, "other": 0}

# API usage limits
DAILY_API_LIMIT = 1000
API_LIMIT_RESET_HOUR = 4  # 4AM UAE time (UTC+4)

# Cost calculation
COST_PER_MILLION_TOKENS = 0.10  # $0.10 per 1M tokens

# Free model identifiers (no cost)
FREE_MODEL_INDICATORS = [":free", "Chimera", "MiMo", "Free", "Devstral", "Llama 3.3", "Fallback", "native"]

# =============================================================================
# SECURITY & PERMISSIONS
# =============================================================================

# Write tools that require special permissions
WRITE_TOOLS = {
    "write_file",
    "replace_file_content",
    "multi_replace_file_content",
    "delete_file",
    "write_to_file"
}

# Code file extensions - only 'Coder' agent can write to these
CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".sh", ".bat", ".ps1",
    ".c", ".cpp", ".h", ".go", ".rs", ".java", ".php", ".rb"
}

# =============================================================================
# MODEL ROUTER CONFIGURATION
# =============================================================================

# Default model for orchestration
DEFAULT_ORCHESTRATION_MODEL = "meta-llama/llama-3.3-70b-instruct:free"

# Model router timeout
MODEL_ROUTER_TIMEOUT = 15  # seconds

# API endpoints
DEFAULT_ENDPOINT = "/run/agent"

# =============================================================================
# STREAMING & EVENTS
# =============================================================================

# SSE (Server-Sent Events) settings
SSE_QUEUE_MAXSIZE = 1000
SSE_HEARTBEAT_INTERVAL = 5.0  # seconds
SSE_STREAM_TIMEOUT = 300.0  # seconds

# Event types that trigger global broadcast
GLOBAL_BROADCAST_EVENTS = [
    "AGENT_COMPLETED",
    "KERNEL_STARTED",
    "WORKFLOW_STRUCTURE",
    "SOVEREIGN_ANNOUNCEMENT",
    "SOVEREIGN_SUMMARY"
]

# =============================================================================
# SYSTEM PATHS
# =============================================================================

# User site packages path (Windows-specific)
USER_SITE_PACKAGES = r"C:\Users\sahte\AppData\Roaming\Python\Python314\site-packages"

# Registry paths for module imports
AGENTS_REGISTRY_PATH = os.path.join(REGISTRY_DIR, "agents")

# =============================================================================
# INITIALIZATION HELPERS
# =============================================================================

def ensure_directories():
    """Create all necessary directories if they don't exist."""
    dirs = [
        LOGS_DIR,
        REGISTRY_DIR,
        BRAIN_DIR,
        STAGING_DIR,
        WORKFLOWS_DIR,
        THREADS_DIR,
        os.path.dirname(DASHBOARD_DIST)
    ]
    for directory in dirs:
        os.makedirs(directory, exist_ok=True)


def get_default_context() -> Dict[str, Any]:
    """Return default context dictionary for agent execution."""
    return {
        "cache_enabled": RESPONSE_CACHE_ENABLED,
        "batch_mode": BATCH_MODE_ENABLED,
        "use_model_router": False,
        "model_preference": "auto",
        "triage_complete": False,
        "brainstorm_verified": False,
        "chain_depth": 0,
        "code_content": ""
    }


# Auto-initialize directories on import
ensure_directories()
