"""Hot Reload Service

Monitors all kernel files and triggers reloads without service restart.
Supports: JSON configs, Python modules, and workflow files.
"""

import os
import sys
import time
import json
import logging
import asyncio
import importlib
from typing import Dict, Callable, List, Optional
from pathlib import Path

logger = logging.getLogger("AgenticCortex.HotReload")


class HotReloadManager:
    """
    Comprehensive hot-reload manager for all kernel files.
    
    Handles:
    - JSON configs (models, workflows, protocols, skills, knowledge)
    - Python modules (api, core, services, utils, registry)
    - Agent files (agents/*.py)
    """
    
    def __init__(self, project_root: str):
        self.project_root = project_root
        self.mtimes = {}
        self.json_caches = {}
        self.module_mtimes = {}
        self._lock = asyncio.Lock()
        self._running = False
        
        # Define all reloadable paths
        self.json_paths = {
            'models': os.path.join(project_root, 'registry', 'models.json'),
            'law_kernel': os.path.join(project_root, 'registry', 'Law_Kernel.json'),
        }
        
        self.json_directories = {
            'workflows': os.path.join(project_root, 'brain', 'workflows'),
            'protocols': os.path.join(project_root, 'brain', 'protocols'),
            'skills': os.path.join(project_root, 'brain', 'skills'),
            'knowledge': os.path.join(project_root, 'brain', 'knowledge'),
        }
        
        self.python_modules = {
            'api': os.path.join(project_root, 'kernel', 'api'),
            'core': os.path.join(project_root, 'kernel', 'core'),
            'services': os.path.join(project_root, 'kernel', 'services'),
            'utils': os.path.join(project_root, 'kernel', 'utils'),
            'registry': os.path.join(project_root, 'registry'),
        }
    
    async def start(self):
        """Start the hot-reload monitoring."""
        logger.info("🔥 Starting Hot-Reload Manager...")
        self._running = True
        
        # Initialize MTIME tracking
        self._init_mtimes()
        
        # Start periodic checks
        asyncio.create_task(self._periodic_reload_check())
        
        logger.info("✅ Hot-Reload Manager active")
        logger.info(f"   - JSON configs: {len(self.json_paths)} files + {len(self.json_directories)} directories")
        logger.info(f"   - Python modules: {len(self.python_modules)} packages")
    
    async def stop(self):
        """Stop the hot-reload manager."""
        self._running = False
        logger.info("🛑 Hot-Reload Manager stopped")
    
    def _init_mtimes(self):
        """Initialize modification times for all tracked files."""
        # Track main JSON files
        for name, path in self.json_paths.items():
            if os.path.exists(path):
                self.mtimes[path] = os.path.getmtime(path)
                logger.debug(f"Tracking JSON: {path}")
        
        # Track JSON directories
        for name, dir_path in self.json_directories.items():
            if os.path.exists(dir_path):
                for root, dirs, files in os.walk(dir_path):
                    for file in files:
                        if file.endswith('.json'):
                            full_path = os.path.join(root, file)
                            self.mtimes[full_path] = os.path.getmtime(full_path)
        
        # Track Python modules
        for name, dir_path in self.python_modules.items():
            if os.path.exists(dir_path):
                for root, dirs, files in os.walk(dir_path):
                    for file in files:
                        if file.endswith('.py') and not file.startswith('__'):
                            full_path = os.path.join(root, file)
                            self.mtimes[full_path] = os.path.getmtime(full_path)
        
        logger.info(f"📊 Monitoring {len(self.mtimes)} files")
    
    async def _periodic_reload_check(self, interval: float = 5.0):
        """Periodically check for file changes."""
        while self._running:
            try:
                await self._check_all_files()
            except Exception as e:
                logger.error(f"Hot-reload check error: {e}")
            
            await asyncio.sleep(interval)
    
    async def _check_all_files(self):
        """Check all tracked files for changes."""
        changed_files = []
        
        async with self._lock:
            for file_path, last_mtime in list(self.mtimes.items()):
                if os.path.exists(file_path):
                    current_mtime = os.path.getmtime(file_path)
                    if current_mtime > last_mtime:
                        self.mtimes[file_path] = current_mtime
                        changed_files.append(file_path)
                else:
                    # File was deleted
                    del self.mtimes[file_path]
            
            # Check for new files in directories
            self._check_new_files()
        
        # Process changes
        for file_path in changed_files:
            await self._handle_file_change(file_path)
    
    def _check_new_files(self):
        """Check for new files in monitored directories."""
        # Check JSON directories for new files
        for name, dir_path in self.json_directories.items():
            if os.path.exists(dir_path):
                for root, dirs, files in os.walk(dir_path):
                    for file in files:
                        if file.endswith('.json'):
                            full_path = os.path.join(root, file)
                            if full_path not in self.mtimes:
                                self.mtimes[full_path] = os.path.getmtime(full_path)
                                logger.info(f"📁 New file detected: {full_path}")
    
    async def _handle_file_change(self, file_path: str):
        """Handle a changed file."""
        try:
            if file_path.endswith('.json'):
                await self._reload_json_file(file_path)
            elif file_path.endswith('.py'):
                await self._reload_python_module(file_path)
        except Exception as e:
            logger.error(f"Failed to reload {file_path}: {e}")
    
    async def _reload_json_file(self, file_path: str):
        """Reload a JSON configuration file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Update cache
            self.json_caches[file_path] = data
            
            # Determine file type and log
            file_name = os.path.basename(file_path)
            if 'models.json' in file_path:
                logger.info(f"🔥 Reloaded models configuration")
            elif 'Law_Kernel.json' in file_path:
                logger.info(f"🔥 Reloaded Law Kernel (security policies)")
            elif 'workflows' in file_path:
                logger.info(f"🔥 Reloaded workflow: {file_name}")
            elif 'protocols' in file_path:
                logger.info(f"🔥 Reloaded protocol: {file_name}")
            elif 'skills' in file_path:
                logger.info(f"🔥 Reloaded skill: {file_name}")
            elif 'knowledge' in file_path:
                logger.info(f"🔥 Reloaded knowledge: {file_name}")
            else:
                logger.info(f"🔥 Reloaded JSON config: {file_name}")
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ Invalid JSON in {file_path}: {e}")
        except Exception as e:
            logger.error(f"❌ Error reloading JSON {file_path}: {e}")
    
    async def _reload_python_module(self, file_path: str):
        """Reload a Python module using importlib."""
        try:
            # Convert file path to module name
            relative_path = os.path.relpath(file_path, self.project_root)
            module_name = relative_path.replace(os.sep, '.').replace('.py', '')
            
            # Check if module is loaded
            if module_name in sys.modules:
                importlib.reload(sys.modules[module_name])
                logger.info(f"🔥 Hot-reloaded Python module: {module_name}")
            else:
                logger.debug(f"📦 Module not loaded yet: {module_name}")
            
        except Exception as e:
            logger.error(f"❌ Error reloading Python module {file_path}: {e}")
    
    def get_json_config(self, config_type: str, filename: str = None) -> Optional[dict]:
        """Get a JSON configuration (from cache or load fresh)."""
        if config_type in self.json_paths:
            file_path = self.json_paths[config_type]
            if file_path in self.json_caches:
                return self.json_caches[file_path]
            
            # Load fresh if not cached
            if os.path.exists(file_path):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        self.json_caches[file_path] = data
                        return data
                except Exception as e:
                    logger.error(f"Error loading JSON {file_path}: {e}")
        
        elif config_type in self.json_directories and filename:
            file_path = os.path.join(self.json_directories[config_type], filename)
            if file_path in self.json_caches:
                return self.json_caches[file_path]
            
            # Load fresh if not cached
            if os.path.exists(file_path):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        self.json_caches[file_path] = data
                        return data
                except Exception as e:
                    logger.error(f"Error loading JSON {file_path}: {e}")
        
        return None
    
    def get_all_json_configs(self, config_type: str) -> Dict[str, dict]:
        """Get all JSON configs of a specific type."""
        configs = {}
        if config_type in self.json_directories:
            dir_path = self.json_directories[config_type]
            if os.path.exists(dir_path):
                for filename in os.listdir(dir_path):
                    if filename.endswith('.json'):
                        name = filename.replace('.json', '')
                        config = self.get_json_config(config_type, filename)
                        if config:
                            configs[name] = config
        return configs
    
    async def force_reload_all(self):
        """Force reload of all configurations."""
        logger.info("🔄 Force reloading all configurations...")
        
        # Reload all JSON files
        for file_path in list(self.mtimes.keys()):
            if file_path.endswith('.json'):
                await self._reload_json_file(file_path)
        
        # Reload all Python modules
        for file_path in list(self.mtimes.keys()):
            if file_path.endswith('.py'):
                await self._reload_python_module(file_path)
        
        logger.info("✅ All configurations reloaded")
    
    async def get_status(self) -> dict:
        """Get hot-reload manager status."""
        return {
            'status': 'active' if self._running else 'stopped',
            'json_configs_cached': len(self.json_caches),
            'files_monitored': len(self.mtimes),
            'json_files': sum(1 for p in self.mtimes if p.endswith('.json')),
            'python_files': sum(1 for p in self.mtimes if p.endswith('.py')),
        }


# Global instance
_hot_reload_manager = None

async def init_hot_reload(project_root: str = None) -> HotReloadManager:
    """Initialize the global hot-reload manager."""
    global _hot_reload_manager
    if _hot_reload_manager is None:
        if project_root is None:
            project_root = os.environ.get('CORTEX_HOME', os.path.dirname(os.path.dirname(__file__)))
        _hot_reload_manager = HotReloadManager(project_root)
        await _hot_reload_manager.start()
    return _hot_reload_manager

def get_hot_reload_manager() -> Optional[HotReloadManager]:
    """Get the global hot-reload manager instance."""
    return _hot_reload_manager
