# !/usr/bin/env python3
# Python 3.12.3
import logging
import logging.handlers
import sys
from time import sleep
from xmlrpc.client import DateTime

from PyQt5.QtCore import QCoreApplication, QTimer, QElapsedTimer
from PyQt5.QtDBus import QDBusConnection, QDBusInterface

from rgb_controller_2 import set_my_colors

logging_enabled: bool = True

# Configure the logging to send logs to the syslog
syslog_handler = logging.handlers.SysLogHandler(address='/dev/log')

# Optionally, format the log message
formatter = logging.Formatter('%(name)s: %(levelname)s - %(message)s')
syslog_handler.setFormatter(formatter)

# Get the root logger and configure it
logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(syslog_handler)

def log_info(message: str):
    if logging_enabled:
        logging.info(f"OpenRGB Setter: {message}")

def is_openrgb_running() -> bool:
    """
    Check if OpenRGB is running on the system.

    :return: True if OpenRGB is running, False otherwise.
    :rtype: Bool
    """
    import subprocess
    result = subprocess.run(['pgrep', '-i', 'openrgb'], stdout=subprocess.PIPE)
    out: bool = result.returncode == 0
    if out:
        log_info("OpenRGB process found.")
    else:
        log_info("OpenRGB process not found.")
    return result.returncode == 0

def is_openrgb_server_ready() -> bool:
    """
    Check if OpenRGB server is ready to accept connections.
    
    :return: True if server is ready, False otherwise.
    :rtype: Bool
    """
    import socket
    try:
        with socket.create_connection(('localhost', 6742), timeout=2):
            log_info("OpenRGB server is ready.")
            return True
    except (ConnectionRefusedError, socket.timeout, OSError):
        log_info("OpenRGB server is not ready.")
        return False


class SessionLockChecker:
    last_check_time: DateTime = DateTime()
    def wait_for_openrgb(self):
        """
        Waits for the OpenRGB application to start and server to be ready.
        Quits the current application if it takes longer than 3 minutes.

        :param self: The instance of the current object.
        :return: None
        """
        if self.elapsed_timer.elapsed() >= 180000:  # 3 minutes in milliseconds
            log_info("OpenRGB not ready after three minutes. Starting monitoring anyway - will apply colors when OpenRGB becomes available.")
            self.start_monitoring()
            return
        
        if not is_openrgb_running() or not is_openrgb_server_ready():
            QTimer.singleShot(5000, self.wait_for_openrgb)  # check every 5 seconds
            return
        
        # Server is ready, now check if devices are detected
        if not self.check_devices_available():
            log_info("OpenRGB server ready but devices not fully detected yet, waiting...")
            QTimer.singleShot(3000, self.wait_for_openrgb)  # check every 3 seconds
            return
        
        # If we get here, both process and server are ready AND devices are detected
        log_info("OpenRGB process, server, and devices are ready.")
        
        # Now try to apply the initial profile
        log_info("Attempting initial profile application...")
        success = self.set_openrgb_profile()
        if success:
            log_info("Initial OpenRGB profile setup completed successfully.")
            # Add a small delay and verify colors were actually applied
            QTimer.singleShot(2000, self.verify_initial_setup)
        else:
            log_info("Initial OpenRGB profile setup failed, but monitoring will continue.")
            
        # Now that OpenRGB is ready, start the session monitoring
        self.start_monitoring()
        
    def start_monitoring(self):
        """
        Start the session lock monitoring now that OpenRGB is available.
        """
        log_info("Starting session lock monitoring...")
        
        # Set up the main monitoring loop
        self.timer = QTimer()
        # noinspection PyUnresolvedReferences
        self.timer.timeout.connect(self.check_session_lock_status)
        self.timer.start(5000)  # Check every 5 seconds

        # Set up D-Bus interface
        self.interface = QDBusInterface(
            'org.gnome.ScreenSaver',
            '/org/gnome/ScreenSaver',
            'org.gnome.ScreenSaver',
            QDBusConnection.sessionBus()
        )
        
        log_info("Session lock monitoring started successfully.")
        
    def verify_initial_setup(self):
        """
        Verify that the initial color setup was successful by checking device states.
        """
        try:
            from rgb_controller_2 import create_openrgb_client_with_retry
            from openrgb.utils import DeviceType
            client = create_openrgb_client_with_retry(max_retries=2, initial_delay=1)
            if client:
                motherboards = client.get_devices_by_type(DeviceType.MOTHERBOARD)
                drams = client.get_devices_by_type(DeviceType.DRAM)
                log_info(f"Initial setup verification: Found {len(motherboards)} motherboard(s), {len(drams)} DRAM device(s)")
                client.disconnect()
            else:
                log_info("Initial setup verification: Could not connect to verify setup")
        except Exception as e:
            log_info(f"Initial setup verification failed: {e}")
            
    def check_devices_available(self) -> bool:
        """
        Check if the required RGB devices (especially motherboard) are detected by OpenRGB.
        
        :return: True if devices are available, False otherwise
        """
        try:
            from rgb_controller_2 import create_openrgb_client_with_retry
            from openrgb.utils import DeviceType
            
            client = create_openrgb_client_with_retry(max_retries=2, initial_delay=0.5)
            if not client:
                log_info("Device check: Could not connect to OpenRGB server")
                return False
            
            motherboards = client.get_devices_by_type(DeviceType.MOTHERBOARD)
            drams = client.get_devices_by_type(DeviceType.DRAM)
            
            client.disconnect()
            
            log_info(f"Device check: Found {len(motherboards)} motherboard(s), {len(drams)} DRAM device(s)")
            
            # We expect at least 1 motherboard and some DRAM
            return len(motherboards) > 0 and len(drams) > 0
            
        except Exception as e:
            log_info(f"Device check failed: {e}")
            return False

    def __init__(self):
        self.was_locked = True
        self.app = QCoreApplication(sys.argv)
        
        # Initialize but don't start monitoring yet
        self.timer = None
        self.interface = None
        
        # First wait for OpenRGB, then start monitoring
        log_info("Waiting for OpenRGB to be available before starting monitoring...")
        self.setup_initial_profile()

    def check_session_lock_status(self):
        """
        Checks the status of the session lock.
        If the session was locked but is now unlocked,
        the OpenRGB profile is applied.

        :return: None
        """
        # Don't check if monitoring hasn't started yet
        if self.interface is None:
            return
            
        if not self.interface.isValid():
            log_info("DBus interface is not valid.")
            return

        locked = self.interface.call('GetActive')

        if locked.type() == locked.InvalidMessage:
            log_info("Failed to call DBus method.")
            return
     
        # Check if the last check time is more than 1 minute ago
        from datetime import datetime, timedelta
        
        # Convert last_check_time to datetime for comparison
        last_check_dt = datetime.strptime(self.last_check_time.value, "%Y%m%dT%H:%M:%S")
        current_time = datetime.now()
        
        if current_time - last_check_dt > timedelta(minutes=1):
            # This means that this status check hasn't happened in more than a minute,
            # although we're checking every 5 seconds.
            # This implies the script was suspended, which suggests the computer might have been asleep,
            # so set the profile now that it's awake, again
            log_info("Forcing the profile to be set due to last check time being more than 1 minute ago.")
            self.set_openrgb_profile()
            self.last_check_time = DateTime(current_time.strftime("%Y%m%dT%H:%M:%S"))
        else:
            self.last_check_time = DateTime(current_time.strftime("%Y%m%dT%H:%M:%S"))
            if locked.arguments()[0]:
                if not hasattr(self, 'was_locked') or not self.was_locked:
                    print("The session is locked.")
                    self.was_locked = True
            else:
                if hasattr(self, 'was_locked') and self.was_locked:
                    print("The session is unlocked.")
    
                    # Check if openrgb process is running and server is ready
                    if is_openrgb_running() and is_openrgb_server_ready():
                        self.set_openrgb_profile()
                    else:
                        log_info("OpenRGB not ready when session unlocked, skipping profile setting.")

    def setup_initial_profile(self):
        """
        Attempt to set the initial profile during startup with proper error handling.
        """
        # Elapsed timer to measure the waiting period
        self.elapsed_timer = QElapsedTimer()
        self.elapsed_timer.start()
        
        log_info("Waiting for OpenRGB process and server to be ready...")
        # Give OpenRGB a moment to start up before checking
        QTimer.singleShot(2000, self.wait_for_openrgb)
    
    
    def set_openrgb_profile(self) -> bool:
        """
        Set the OpenRGB profile with proper error handling.
        
        :return: True if successful, False otherwise
        """
        try:
            success = set_my_colors()
            if success:
                self.was_locked = False
                log_info("OpenRGB profile applied successfully.")
                return True
            else:
                log_info("Failed to apply OpenRGB profile.")
                return False
        except Exception as e:
            log_info(f"Exception while setting OpenRGB profile: {e}")
            return False

    def run(self):
        self.app.exec_()


if __name__ == "__main__":
    checker = SessionLockChecker()
    checker.run()