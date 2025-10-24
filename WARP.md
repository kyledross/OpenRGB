# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project Overview

This is a Python daemon that automatically manages RGB lighting on hardware components based on desktop session state. The application monitors for session lock/unlock events and system wake events, applying appropriate RGB color schemes when the desktop becomes active.

### Core Functionality

- **Session Monitoring**: Uses D-Bus to monitor GNOME screen saver lock/unlock events
- **RGB Control**: Communicates with OpenRGB server to control motherboard and DRAM RGB lighting
- **OS-Specific Color Schemes**: Automatically detects the Linux distribution and applies corresponding color themes
- **Robust Connection Handling**: Implements retry logic and graceful error handling for OpenRGB server connections

## Architecture

### Main Components

1. **`main.py`** - Primary daemon that handles session monitoring and orchestrates RGB updates
   - `SessionLockChecker` class manages the main event loop and D-Bus monitoring
   - Handles initial profile setup with timeout logic
   - Detects system sleep/wake events by monitoring check intervals

2. **`rgb_controller_2.py`** - RGB lighting controller and color scheme definitions
   - `set_my_colors()` - Main entry point for applying RGB profiles
   - OS detection logic to choose appropriate color schemes
   - Gradient generation system with smooth and dithered options
   - Connection retry logic with exponential backoff

### Color Scheme System

The application automatically detects the Linux distribution and applies themed colors:
- **Fedora**: Dot matrix wallpaper colors (purple, red, yellow gradient)
- **Ubuntu**: Ubuntu brand colors (purple to orange gradient)
- **Other**: Blue fallback

Color gradients are generated using a 3-color system with configurable smooth or dithered blending.

## Development Environment

### Setup

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Dependencies

- `openrgb-python>=0.3.3` - Python client for OpenRGB
- `PyQt5` - For D-Bus integration and event loop management

### OpenRGB Server Setup

The OpenRGB server must be running and accessible on `localhost:6742`. Typical setup:

```bash
# Install OpenRGB AppImage or package
# Run with server mode enabled:
OpenRGB --startminimized --server --server-host localhost --server-port 6742
```

## Running the Application

**Important**: This is a long-running daemon that monitors session state continuously. When starting manually (e.g., for testing or development), use detached/background mode to avoid blocking the terminal.

### Primary Usage

```bash
# Using the virtual environment directly (foreground)
.venv/bin/python main.py

# Run in background (detached mode)
nohup .venv/bin/python main.py > /tmp/openrgb-setter.log 2>&1 &

# Using the provided shell script
./start.sh
```

### Testing Individual Components

```bash
# Test RGB controller directly (applies colors immediately)
python test.py

# Test OpenRGB connection and device enumeration
python test2.py

# Check what RGB devices are currently detected
python device_test.py
```

## Development Workflows

### Testing RGB Patterns

Use `test.py` to quickly test color application without session monitoring:

```python path=test.py start=1
from rgb_controller_2 import set_my_colors

set_my_colors()
```

### Testing OpenRGB Connection

Use `test2.py` to test direct OpenRGB communication:

```python path=test2.py start=1
from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType

client = OpenRGBClient()
client.clear()  # Turns everything off

motherboard = client.get_devices_by_type(DeviceType.MOTHERBOARD)[0]
motherboard.set_color(RGBColor(0, 255, 0))
```

### Key Testing Scenarios

1. **Session Lock/Unlock**: Test the main functionality by locking and unlocking the desktop
2. **System Sleep/Wake**: Test wake detection by suspending and resuming the system
3. **OpenRGB Connection Loss**: Stop/start OpenRGB server to test reconnection logic
4. **OS Detection**: Test color schemes by temporarily modifying `/etc/os-release`
5. **Device Detection**: Use `device_test.py` to verify what RGB devices are currently detected

## Project Structure

```
OpenRGB/
├── main.py                    # Session monitoring daemon
├── rgb_controller_2.py        # RGB control and color schemes
├── requirements.txt           # Python dependencies
├── start.sh                   # Launcher script
├── readme.md                  # Basic usage instructions
├── test.py                    # Simple RGB test
├── test2.py                   # OpenRGB connection test
├── device_test.py             # Device enumeration and detection test
├── test_background_colors.py  # Additional color tests
├── test_background_rgb.py     # Additional RGB tests
└── .venv/                     # Python virtual environment
```

## Key Implementation Details

### Session Monitoring Logic

The daemon uses multiple detection methods:
- D-Bus calls to `org.gnome.ScreenSaver.GetActive()` every 5 seconds
- Time gap detection to identify system sleep/wake events
- 3-minute timeout for initial OpenRGB connection attempts

### Critical Boot-Time Device Detection

**Important**: The script implements a three-stage initialization process to handle hardware timing issues at boot:

1. **Process Detection**: Waits for OpenRGB process to start
2. **Server Readiness**: Waits for OpenRGB server to accept connections
3. **Device Detection**: Waits for RGB devices to be fully detected and available

**Why This Matters**: During boot, RGB hardware initializes at different rates:
- DRAM RGB controllers typically initialize quickly
- Motherboard RGB controllers can take 5-10 seconds longer to be detected by OpenRGB
- Without device detection waiting, the script would "successfully" apply colors to an empty device list

The `check_devices_available()` method ensures both motherboard and DRAM devices are detected before color application, preventing the common issue where boot-time color setting appears to work in logs but doesn't actually set motherboard colors.

### RGB Device Handling

- Targets `MOTHERBOARD` and `DRAM` device types specifically
- Sets devices to "Direct" mode for full LED control
- Applies gradients per zone, not per device
- Uses zone LED count to determine gradient length

### LED Strip Truncation

The application implements device-specific LED truncation for certain hardware:

- **38-LED Addressable Strip**: Automatically identified by device type (MOTHERBOARD), zone name ("Aura Addressable"), and LED count (38)
- **Truncation Behavior**: Color gradient is applied to only 56% of the strip length (~21 LEDs), with remaining LEDs turned off (black)
- **Device Identification**: Uses `identify_device_and_zone()` to match specific device/zone/LED count combinations
- **Extensibility**: Additional devices can be configured for truncation by modifying `is_truncated_led_strip()`

This feature is useful for LED strips where the full length shouldn't be illuminated but the gradient should still be visible on a portion of the strip.

### Error Handling

- Exponential backoff retry for OpenRGB connections (up to 5 attempts)
- Graceful degradation when OpenRGB is unavailable
- Comprehensive logging to syslog with identifiable prefixes
- Non-blocking initialization to prevent startup failures

## Troubleshooting

### OpenRGB Connection Issues

- Verify OpenRGB server is running: `pgrep -i openrgb`
- Check server port availability: `netstat -ln | grep 6742`
- Review logs in system journal: `journalctl | grep "OpenRGB Setter"`

### Session Detection Problems

- Ensure running on GNOME desktop environment
- Check D-Bus session availability
- Verify screen saver service is active: `systemctl --user status gnome-screensaver`

### Color Application Issues

- Test with `test.py` to isolate RGB control problems
- Check device compatibility with OpenRGB
- Verify devices are set to compatible modes in OpenRGB GUI

### Boot-Time Color Setting Problems

If colors aren't applied at boot despite successful logs:

- Check device detection in logs: Look for "Device check: Found X motherboard(s), Y DRAM device(s)"
- If motherboard count is 0 during boot but >0 when manually tested, increase device detection timeout
- Use `device_test.py` to verify current device availability: `python device_test.py`
- Hardware-specific: Some motherboards have BIOS settings that affect RGB initialization timing

## Development Notes

- The gradient system supports both smooth blending and dithered patterns
- OS detection falls back gracefully through multiple methods
- Time-based wake detection compensates for suspended timer intervals
- Connection retry logic prevents permanent failures from temporary network issues