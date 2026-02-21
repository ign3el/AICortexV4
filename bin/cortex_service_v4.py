"""
Cortex V4 Windows Service
- Kernel V4.0 (Final)
- Auto-start on system boot
- Dashboard rebuild on startup
- Proper logging and error handling
"""

import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import sys
import os
import subprocess
import time
import logging
from pathlib import Path

# ==================== CONFIGURATION ====================
CORTEX_HOME = r"C:\AICortexV4"
KERNEL_SCRIPT = os.path.join(CORTEX_HOME, "kernel", "kernel.py")
DASHBOARD_DIR = os.path.join(CORTEX_HOME, "dashboard")
PYTHON_EXE = sys.executable  # Use current Python interpreter
LOGS_DIR = os.path.join(CORTEX_HOME, "logs")
SERVICE_NAME = "CortexV4Kernel"
SERVICE_DISPLAY = "Cortex V4 Kernel"

# ==================== LOGGING ====================
os.makedirs(LOGS_DIR, exist_ok=True)
log_file = os.path.join(LOGS_DIR, "service.log")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ==================== DASHBOARD REBUILD ====================
def rebuild_dashboard():
    """Rebuild dashboard with npm run build"""
    try:
        logger.info("Starting dashboard rebuild...")
        
        # Check if npm exists
        result = subprocess.run(
            ["npm", "--version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode != 0:
            logger.warning("npm not found, skipping dashboard rebuild")
            return False
        
        # Run npm build
        logger.info(f"Running: npm run build in {DASHBOARD_DIR}")
        result = subprocess.run(
            ["npm", "run", "build"],
            cwd=DASHBOARD_DIR,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            logger.info("Dashboard rebuild successful")
            logger.info(f"Build output:\n{result.stdout}")
            return True
        else:
            logger.error(f"Dashboard rebuild failed: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        logger.error("Dashboard rebuild timed out (>60s)")
        return False
    except Exception as e:
        logger.error(f"Dashboard rebuild error: {e}")
        return False

# ==================== SERVICE CLASS ====================
class CortexV4Service(win32serviceutil.ServiceFramework):
    _svc_name_ = SERVICE_NAME
    _svc_display_name_ = SERVICE_DISPLAY
    _svc_description_ = "Cortex V4 Enterprise AI Orchestration Kernel - Auto-start with dashboard rebuild"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        socket.setdefaulttimeout(60)
        self.process = None
        self.is_stopping = False

    def SvcStop(self):
        """Stop the service"""
        logger.info("Service stop requested")
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)
        self.is_stopping = True
        
        # Gracefully terminate kernel process
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=10)
            except Exception as e:
                logger.error(f"Error terminating process: {e}")
                if self.process.poll() is None:
                    self.process.kill()

    def SvcDoRun(self):
        """Start the service"""
        logger.info("Service starting...")
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, '')
        )
        self.main()

    def main(self):
        """Main service loop"""
        try:
            # Step 1: Rebuild dashboard
            logger.info("=" * 60)
            logger.info("CORTEX V4 SERVICE STARTUP")
            logger.info("=" * 60)
            logger.info("Step 1: Rebuilding dashboard...")
            
            rebuild_dashboard()
            
            # Step 2: Verify kernel script exists
            logger.info("Step 2: Verifying kernel script...")
            if not os.path.exists(KERNEL_SCRIPT):
                logger.error(f"Kernel script not found: {KERNEL_SCRIPT}")
                return
            logger.info(f"Kernel script found: {KERNEL_SCRIPT}")
            
            # Step 3: Start kernel process
            logger.info("Step 3: Starting kernel process...")
            logger.info(f"Python: {PYTHON_EXE}")
            logger.info(f"Script: {KERNEL_SCRIPT}")
            
            stdout_log = os.path.join(LOGS_DIR, "kernel_stdout.log")
            stderr_log = os.path.join(LOGS_DIR, "kernel_stderr.log")
            
            with open(stdout_log, 'w') as stdout_f, open(stderr_log, 'w') as stderr_f:
                self.process = subprocess.Popen(
                    [PYTHON_EXE, KERNEL_SCRIPT],
                    stdout=stdout_f,
                    stderr=stderr_f,
                    cwd=CORTEX_HOME
                )
            
            logger.info(f"Kernel started with PID: {self.process.pid}")
            logger.info("Cortex V4 service fully operational")
            logger.info("=" * 60)
            
            # Step 4: Monitor process
            while not self.is_stopping:
                rc = win32event.WaitForSingleObject(self.hWaitStop, 5000)
                if rc == win32event.WAIT_OBJECT_0:
                    logger.info("Service stop signal received")
                    break
                
                # Check if process is still alive
                if self.process.poll() is not None:
                    logger.error("Kernel process died unexpectedly!")
                    logger.error(f"Exit code: {self.process.returncode}")
                    if not self.is_stopping:
                        logger.info("Attempting to restart kernel...")
                        # Restart kernel if it crashed
                        with open(stdout_log, 'a') as stdout_f, open(stderr_log, 'a') as stderr_f:
                            stdout_f.write(f"\n--- RESTART at {time.ctime()} ---\n")
                            stderr_f.write(f"\n--- RESTART at {time.ctime()} ---\n")
                            self.process = subprocess.Popen(
                                [PYTHON_EXE, KERNEL_SCRIPT],
                                stdout=stdout_f,
                                stderr=stderr_f,
                                cwd=CORTEX_HOME
                            )
                        logger.info(f"Kernel restarted with PID: {self.process.pid}")
            
            logger.info("Service loop ended")
            
        except Exception as e:
            logger.error(f"Service error: {e}", exc_info=True)
        finally:
            if self.process and self.process.poll() is None:
                logger.info("Terminating kernel process...")
                self.process.terminate()
                try:
                    self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    logger.warning("Force killing kernel process...")
                    self.process.kill()

# ==================== CLI INTERFACE ====================
if __name__ == '__main__':
    if len(sys.argv) > 1:
        if sys.argv[1] == 'install':
            logger.info(f"Installing {SERVICE_NAME} service...")
            win32serviceutil.InstallService(
                CortexV4Service,
                SERVICE_NAME,
                SERVICE_DISPLAY,
                startType=win32service.SERVICE_AUTO_START
            )
            logger.info("Service installed successfully with AUTO_START")
            
        elif sys.argv[1] == 'remove':
            logger.info(f"Removing {SERVICE_NAME} service...")
            win32serviceutil.RemoveService(SERVICE_NAME)
            logger.info("Service removed")
            
        elif sys.argv[1] == 'start':
            logger.info(f"Starting {SERVICE_NAME} service...")
            win32serviceutil.StartService(SERVICE_NAME)
            logger.info("Service started")
            
        elif sys.argv[1] == 'stop':
            logger.info(f"Stopping {SERVICE_NAME} service...")
            win32serviceutil.StopService(SERVICE_NAME)
            logger.info("Service stopped")
            
        elif sys.argv[1] == 'restart':
            logger.info(f"Restarting {SERVICE_NAME} service...")
            win32serviceutil.StopService(SERVICE_NAME)
            time.sleep(2)
            win32serviceutil.StartService(SERVICE_NAME)
            logger.info("Service restarted")
            
        else:
            win32serviceutil.HandleCommandLine(CortexV4Service)
    else:
        win32serviceutil.HandleCommandLine(CortexV4Service)
