# !/usr/bin/env python3
# Python 3.12.3
import logging
import logging.handlers
import sys
from time import sleep
from xmlrpc.client import DateTime

from PyQt5.QtCore import QCoreApplication, QTimer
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


class SessionLockChecker:
    last_check_time: DateTime = DateTime()
    def wait_for_openrgb(self):
        """
        Waits for the OpenRGB application to start and quits the current application if it takes longer than 2 minutes.

        :param self: The instance of the current object.
        :return: None
        """
        if self.elapsed_timer.elapsed() >= 120000:
            log_info("OpenRGB not found after two minutes.")
            self.app.quit()
        if not is_openrgb_running():  # 2 minutes in milliseconds
            QTimer.singleShot(5000, self.wait_for_openrgb)  # check every 5 seconds

    def __init__(self):
        from PyQt5.QtCore import QElapsedTimer
        # Elapsed timer to measure the waiting period
        self.elapsed_timer = QElapsedTimer()
        self.elapsed_timer.start()
        log_info("Waiting for OpenRGB process to start...")
        self.wait_for_openrgb()
        log_info("Waiting 15 seconds for OpenRGB to settle down...")
        sleep(15)
        self.set_openrgb_profile()

        self.was_locked = True
        self.app = QCoreApplication(sys.argv)
        self.timer = QTimer()
        # noinspection PyUnresolvedReferences
        self.timer.timeout.connect(self.check_session_lock_status)
        self.timer.start(5000)  # Check every 5 seconds

        self.interface = QDBusInterface(
            'org.gnome.ScreenSaver',
            '/org/gnome/ScreenSaver',
            'org.gnome.ScreenSaver',
            QDBusConnection.sessionBus()
        )

    def check_session_lock_status(self):
        """
        Checks the status of the session lock.
        If the session was locked but is now unlocked,
        the OpenRGB profile is applied.

        :return: None
        """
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
    
                    # Check if openrgb process is running
                    if is_openrgb_running():
                        self.set_openrgb_profile()

    def set_openrgb_profile(self):
        set_my_colors()
        self.was_locked = False
        log_info("OpenRGB profile applied.")

    def run(self):
        self.app.exec_()


if __name__ == "__main__":
    checker = SessionLockChecker()
    checker.run()