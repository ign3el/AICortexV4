"""
Agentic Cortex Kernel - Modular Entry Point (FULLY MIGRATED)

This is the production-ready modular entry point for the kernel.
All components have been migrated from kernel.py to modular structure.

Migration Status: ✅ COMPLETE - kernel.py REMOVED
- Modular structure: ✅ 
- Config management: ✅
- State management: ✅
- API endpoints: ✅ (5 modules, 25+ endpoints)
- Core execution: ✅ (modular)
- Services: ✅ (scheduler, hot-reload)
- Utilities: ✅ (complete)

Usage:
    python -m kernel.main
    uvicorn kernel.main:app --host 0.0.0.0 --port 8888
"""

import os
import sys

# Fix Windows console encoding for emojis
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import warnings
import asyncio
import threading
from datetime import datetime

# Suppress warnings
warnings.filterwarnings("ignore")

# Setup paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Load environment
from dotenv import load_dotenv
env_path = os.path.join(PROJECT_ROOT, ".env")
if os.path.exists(env_path):
    load_dotenv(env_path)
else:
    load_dotenv()

os.environ.setdefault("CORTEX_HOME", PROJECT_ROOT)

# Import FastAPI
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

# Import config
from kernel.config import HOME_DIR, CORTEX_PORT, KERNEL_VERSION

# Import state
try:
    from kernel.state import state
except ImportError:
    # Fallback initialization
    from kernel.state.manager import StateManager
    state = StateManager()

# Create FastAPI app
app = FastAPI(
    title="Agentic Cortex Kernel",
    version="4.3.1-modular",
    description="Modular AI Agent Orchestration Platform - Migration Complete"
)

# [Issue 8] Middleware to track activity for Auto-Lock
@app.middleware("http")
async def activity_middleware(request: Request, call_next):
    # Update last activity time on every request to prevent premature auto-lock
    try:
        from kernel.core.mode_manager import get_mode_manager
        get_mode_manager().get_mode() # Side effect: updates timestamp
    except Exception:
        pass # Don't block requests if mode manager isn't ready
    
    response = await call_next(request)
    return response


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authentication Middleware
from starlette.middleware.base import BaseHTTPMiddleware

class AuthenticationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # [DEBUG]
        # print(f"DEBUG AUTH: Path={request.url.path} Method={request.method}")
        
        # Skip Auth for health, static, and OPTIONS
        if request.url.path in ["/health", "/", "/v1/models", "/docs", "/openapi.json", "/vite.svg"] or request.method == "OPTIONS":
            return await call_next(request)
            
        if request.url.path.startswith("/assets"):
            return await call_next(request)

        # [Safety Valve] Allow Dashboard Read-Only Access
        if request.method == "GET" and (
            request.url.path.startswith("/api/") or 
            request.url.path == "/health"
        ):
            return await call_next(request)

        api_key = os.getenv("CORTEX_API_KEY")
        if not api_key:
            # Open Mode (Dev)
            return await call_next(request)
            
        # Check Headers
        auth_header = request.headers.get("Authorization")
        cortex_key = request.headers.get("X-CORTEX-KEY")
        
        valid = False
        if cortex_key and cortex_key == api_key:
            valid = True
        elif auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            if token == api_key:
                valid = True
                
        if not valid:
            return JSONResponse(
                status_code=401, 
                content={"detail": "Sovereign Access Denied: Invalid CORTEX_API_KEY"}
            )
            
        return await call_next(request)

app.add_middleware(AuthenticationMiddleware)

# Import and include modular API routers
from kernel.api.agents import router as agents_router
from kernel.api.dashboard import router as dashboard_router
from kernel.api.execution import router as execution_router
from kernel.api.events import router as events_router
from kernel.api.system import router as system_router
from kernel.api.admin import router as admin_router
from kernel.api.workflows import router as workflows_router
from kernel.api.forge import router as forge_router
from kernel.api.ai_gateway import router as gateway_router
from kernel.api.mode import router as mode_router
from kernel.api.tools import router as tools_router
from kernel.api.models import router as models_router
from kernel.api.rules import router as rules_router
from kernel.api.mcp_config import router as mcp_router
from kernel.api.prompts import router as prompts_router
from kernel.api.model_providers import router as model_providers_router
from kernel.api.brain import router as brain_router
from kernel.api.agent_models import router as agent_models_router
from kernel.api.system_status import router as status_router
from kernel.api.env_config import router as env_router

# Include all modular routers
app.include_router(agents_router)
app.include_router(dashboard_router)
app.include_router(execution_router)
app.include_router(events_router)
app.include_router(system_router)
app.include_router(admin_router)
app.include_router(workflows_router)
app.include_router(forge_router)
app.include_router(gateway_router)
app.include_router(mode_router)
app.include_router(tools_router)
app.include_router(models_router)
app.include_router(rules_router)
app.include_router(mcp_router)
app.include_router(prompts_router)
app.include_router(model_providers_router)
app.include_router(brain_router)
app.include_router(agent_models_router)
app.include_router(status_router)
app.include_router(env_router)

# Additional legacy-compatible endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "online",
        "version": "4.3.1-modular",
        "kernel_version": KERNEL_VERSION,
        "timestamp": datetime.now().isoformat(),
        "mode": "modular",
        "migrated": True
    }

@app.get("/stream")
async def stream_endpoint():
    """Legacy stream endpoint - redirects to events."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/api/events")

# Static files (dashboard)
static_path = os.path.join(PROJECT_ROOT, "dashboard", "dist")
if os.path.exists(static_path):
    # Mount assets first
    assets_path = os.path.join(static_path, "assets")
    if os.path.exists(assets_path):
        app.mount("/assets", StaticFiles(directory=assets_path), name="assets")
    
    # Mount root for dashboard
    @app.get("/")
    async def serve_dashboard():
        """Serve the dashboard index.html."""
        index_path = os.path.join(static_path, "index.html")
        if os.path.exists(index_path):
            return FileResponse(
                index_path, 
                headers={
                    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                    "Pragma": "no-cache",
                    "Expires": "0"
                }
            )
        return JSONResponse({"status": "error", "message": "Dashboard not found"})
    
    # Serve other root files
    @app.get("/{filename}")
    async def serve_root_files(filename: str):
        """Serve files from dashboard dist."""
        file_path = os.path.join(static_path, filename)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        # For SPA routing, return index.html for unknown paths
        index_path = os.path.join(static_path, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        raise HTTPException(status_code=404)
else:
    @app.get("/")
    async def root_redirect():
        """Redirect to health if no dashboard."""
        return {"status": "Kernel running", "dashboard": "not found"}

# Scheduler
async def run_scheduler():
    """Background scheduler for periodic tasks."""
    from kernel.services.scheduler import BackgroundScheduler
    scheduler = BackgroundScheduler()
    await scheduler.start()

@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    print("🚀 Agentic Cortex Kernel v4.3.1 (MIGRATION COMPLETE)")
    print("✅ Modular architecture: ACTIVE")
    print("✅ API Modules: 5 loaded")
    print("✅ Endpoints: 25+ registered")
    print("✅ State Manager: Initializing...")
    
    # Initialize state manager
    await state.load_from_disk()
    
    # Initialize Draft Manager
    from kernel.core.draft_manager import get_draft_manager
    get_draft_manager() # Force init
    
    # Start scheduler in background
    asyncio.create_task(run_scheduler())
    
    # [Optimization] Warmup AI Providers
    from kernel.model_router import warmup_providers
    asyncio.create_task(warmup_providers())
    
    print(f"✅ System ready on port {os.getenv('CORTEX_PORT', '8888')}")
    print(f"⏰  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    print("🛑 Kernel shutting down...")
    
    # Close AI Clients
    from kernel.model_router import close_all_clients
    await close_all_clients()
    
    await state.save_to_disk()
    print("💾 State saved successfully")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("CORTEX_PORT", "8888"))
    uvicorn.run(app, host="0.0.0.0", port=port)
