"""Background Scheduler Service

Handles periodic tasks, hot-reload checks, and maintenance.
"""

import os
import asyncio
import logging
import json
from datetime import datetime
from typing import Callable, Any

import kernel.config as config
# from kernel.config import HOME_DIR, WORKFLOWS_DIR, PULSE_FILE (Circular Import Fix)
CORTEX_HOME = config.HOME_DIR
WORKFLOWS_DIR = config.WORKFLOWS_DIR
PULSE_FILE = config.PULSE_FILE

from kernel.state import state

logger = logging.getLogger("AgenticCortex.Scheduler")


class BackgroundScheduler:
    """Schedules and manages background tasks."""
    
    def __init__(self):
        self.tasks = []
        self.running = False
        self.workflow_mtimes = {}
    
    async def start(self):
        """Start the scheduler with all periodic tasks."""
        self.running = True
        logger.info("⏰ Scheduler starting...")
        
        # Initialize hot-reload manager
        try:
            from kernel.services.hot_reload import init_hot_reload
            await init_hot_reload()
            logger.info("🔥 Hot-reload manager initialized")
        except Exception as e:
            logger.error(f"Failed to initialize hot-reload: {e}")
        
        # Schedule heartbeat pulse
        self.schedule_periodic(self._pulse_heartbeat, 5.0)
        
        # Schedule workflow file monitoring
        self.schedule_periodic(self._check_workflow_files, 10.0)
        
        # Schedule state persistence
        self.schedule_periodic(self._save_state, 60.0)
        
        logger.info("✅ Scheduler started with 4 periodic tasks")
    
    async def stop(self):
        """Stop the scheduler."""
        self.running = False
        for task in self.tasks:
            task.cancel()
        logger.info("⏰ Scheduler stopped")
    
    def schedule_periodic(self, callback: Callable, interval: float):
        """Schedule a periodic task."""
        async def wrapper():
            while self.running:
                try:
                    await callback()
                except Exception as e:
                    logger.error(f"Scheduled task error: {e}")
                await asyncio.sleep(interval)
        
        task = asyncio.create_task(wrapper())
        self.tasks.append(task)
        return task
    
    async def _pulse_heartbeat(self):
        """Write heartbeat pulse to brain/pulse.json."""
        try:
            pulse_data = {
                "status": "online",
                "timestamp": datetime.now().isoformat(),
                "kernel_version": "V4.3 Modular",
                "memory_fusion": "active",
                "mode": "modular"
            }
            
            # Ensure brain directory exists
            brain_dir = os.path.join(CORTEX_HOME, "brain")
            os.makedirs(brain_dir, exist_ok=True)
            
            pulse_path = os.path.join(brain_dir, "pulse.json")
            with open(pulse_path, 'w', encoding='utf-8') as f:
                json.dump(pulse_data, f, indent=2)
            
            # Log only every 6 iterations (every 30 seconds)
            now = datetime.now()
            if now.second % 30 == 0:
                logger.info(f"💓 Heartbeat pulse at {now.strftime('%H:%M:%S')}")
                
        except Exception as e:
            logger.error(f"Heartbeat error: {e}")
    
    async def _check_workflow_files(self):
        """Check for workflow file changes."""
        try:
            if not os.path.exists(WORKFLOWS_DIR):
                return
            
            current_files = {f for f in os.listdir(WORKFLOWS_DIR) if f.endswith(".json")}
            cached_files = set(self.workflow_mtimes.keys())
            
            # Files deleted
            for filename in cached_files - current_files:
                if filename in self.workflow_mtimes:
                    del self.workflow_mtimes[filename]
                    logger.info(f"🗑️ Workflow '{filename}' removed from cache")
            
            # Files added or modified
            for filename in current_files:
                filepath = os.path.join(WORKFLOWS_DIR, filename)
                try:
                    mtime = os.path.getmtime(filepath)
                    if filename not in self.workflow_mtimes or mtime > self.workflow_mtimes[filename]:
                        self.workflow_mtimes[filename] = mtime
                        logger.info(f"📝 Workflow '{filename}' updated (mtime: {mtime})")
                except Exception as e:
                    logger.error(f"Error checking workflow '{filename}': {e}")
                    
        except Exception as e:
            logger.error(f"Workflow check error: {e}")
    
    async def _save_state(self):
        """Periodic state save."""
        try:
            await state.save_to_disk()
            logger.debug("💾 Periodic state saved")
        except Exception as e:
            logger.error(f"State save error: {e}")
