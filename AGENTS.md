# AGENTS.md

This document is provided to AI agents (like Warp) to help them understand how to work with this codebase.

## Build Commands

### Linux
```bash
# Install dependencies (Debian/Ubuntu)
sudo apt install git build-essential qtcreator qtbase5-dev qtchooser qt5-qmake qtbase5-dev-tools libusb-1.0-0-dev libhidapi-dev pkgconf libmbedtls-dev qttools5-dev-tools

# Build from source
mkdir build
cd build
qmake ../OpenRGB.pro
make -j$(nproc)

# Run (from build directory)
./openrgb

# Install (optional)
sudo make install
```

### Test Commands
There is no formal test suite included in this project. Manual testing involves:
- Running OpenRGB and verifying device detection
- Testing profile loading/saving
- Verifying suspend/resume functionality on Linux with systemd
- Testing network client/server functionality

## High-Level Architecture

### Core Components

**ResourceManager** (`ResourceManager.h/cpp`)
- Central hub managing all RGB controllers and system resources
- Handles device detection through registered detector functions
- Manages I2C/SMBus buses, HID devices, and network connections
- Provides callbacks for device list changes and detection progress
- Thread-safe controller registration/unregistration

**RGBController** (`RGBController/RGBController.h/cpp`)
- Abstract base class defining the standardized API for all RGB devices
- Device-agnostic interface with device info, LED zones, modes, and colors
- Each device type implements its own RGBController subclass (e.g., `RGBController_CorsairPeripheral`)
- Vector-based data structures for LEDs, zones, modes, and colors (0x00BBGGRR format)
- Supports both fixed and resizable LED zones
- Matrix maps for 2D LED layouts (keyboards, etc.)

**ProfileManager** (`ProfileManager.h/cpp`)
- Saves and loads RGB profiles to/from disk
- Profiles stored as `.orp` files in `~/.config/OpenRGB/`
- Can save/load device sizes for ARGB zones
- **CRITICAL BUG FIX**: Previously had a race condition where profiles loaded into controller memory but `UpdateMode()` was never called, causing USB/HID devices to fail profile loading ~50% of the time. Fixed by adding `load_controller->UpdateMode()` call at line 379 in `ProfileManager.cpp`.

**NetworkServer/NetworkClient** (`NetworkServer.h/cpp`, `NetworkClient.h/cpp`)
- Implements OpenRGB SDK protocol for remote control
- Allows multiple OpenRGB instances to synchronize
- Third-party applications can control RGB via the SDK

**SettingsManager** (`SettingsManager.h/cpp`)
- Manages application settings stored in JSON format (`~/.config/OpenRGB/OpenRGB.json`)
- Includes autostart, suspend/resume, network server, and UI preferences

### Controller Architecture

**Three-Part Device Support Pattern**:
1. **Controller** (`Controllers/<Device>/Controller.cpp/h`) - Low-level device communication, protocol implementation, packet construction
2. **Detector** (`Controllers/<Device>/Detector.cpp`) - Scans system interfaces (HID/I2C/USB) for devices, registers them with ResourceManager
3. **RGBController** (`Controllers/<Device>/RGBController_<Device>.cpp/h`) - Implements OpenRGB's standardized RGBController API for the device

**Detector Types**:
- `REGISTER_HID_DETECTOR` - USB HID devices (keyboards, mice, peripherals)
- `REGISTER_I2C_DETECTOR` - I2C/SMBus devices (motherboards, RAM, GPUs)
- `REGISTER_I2C_PCI_DETECTOR` - I2C devices on specific PCI cards (GPUs)
- `REGISTER_I2C_DIMM_DETECTOR` - DRAM modules with SPD filtering
- `REGISTER_DETECTOR` - Generic/manual devices (network, serial, libusb)

### Build System

**QMake-based** (`OpenRGB.pro`)
- Qt5 project file using QMake build system
- Requires C++17 for `std::filesystem`
- Automatically discovers all `.cpp`/`.h`/`.ui` files in `Controllers/` and `qt/` directories
- OS-specific file filtering: suffixes `_Windows`, `_Linux`, `_FreeBSD`, `_MacOS` control compilation
- Version string derived from git commits since last release tag
- Dependencies: Qt5, libusb, hidapi, mbedtls, and bundled third-party libraries in `dependencies/`

### User Interface

**Qt-based GUI** (`qt/`)
- Main dialog: `qt/OpenRGBDialog/`
- Device view: `qt/OpenRGBDevicePage/`
- Settings page: `qt/OpenRGBSettingsPage/` (autostart, suspend/resume, network, etc.)
- Per-device pages for device info, LEDs, zones, modes
- Plugin system: `qt/OpenRGBPluginsPage/`

### Suspend/Resume (Linux)

**SuspendResumeLoginManager** (`SuspendResume/SuspendResume_Linux_FreeBSD.cpp`)
- Listens for systemd's `PrepareForSleep` DBus signal from `org.freedesktop.login1`
- When resuming (signal with `mode=false`), triggers `OnResume()` in OpenRGBDialog
- **Requires OpenRGB to remain running** - if launched with `--profile` argument only, OpenRGB exits after loading profile and cannot receive signals
- Profile loading on resume configured via Settings → User Interface → "Set profile on resume"

### Plugin System

**PluginManager** (`PluginManager.h/cpp`)
- Loads shared library plugins from plugin directory
- Plugins implement `OpenRGBPluginInterface` (`OpenRGBPluginInterface.h`)
- Provides access to ResourceManager for device control

### Data Structures

**LED** - Name + Value (implementation-specific)
**Zone** - Named logical grouping of contiguous LEDs with type (Single/Linear/Matrix), resizable bounds, optional matrix map, optional segments
**Mode** - Device lighting mode with speed/brightness/color parameters
**Colors Vector** - 32-bit colors in 0x00BBGGRR format
**Matrix Map** - 2D grid mapping LEDs to physical positions
**Segment** - Sub-division of zone for daisy-chained components

## Important Project Conventions

### Code Style (from CONTRIBUTING.md)

**Functional Style**:
- Prefer C-style over C++ style where possible
- Use C arrays for fixed-length containers, `std::vector` for variable-length
- Use C strings for fixed-length strings, `std::string` for variable-length
- Use `#define` over const variables unless pointer needed
- `struct` for data only, `class` for objects with functions
- Use C-style indexed for loops, not range-based
- Avoid `auto` type - use explicit types
- Use LogManager instead of printf/cout/QDebug
- Only use Qt types in `qt/` folder

**Non-functional Style**:
- 4 spaces per tab (spaces, not tabs)
- Opening/closing braces on their own lines
- Indent code inside braces, not the braces themselves
- Capitalize hex literals: `0xFF` not `0xff`
- No space between keyword and parenthesis: `if(TRUE)` not `if (TRUE)`
- `snake_case` for variables, `CamelCase` for functions/classes
- Comment box style:
```cpp
/*---------------------------------------------------------*\
| This is a comment                                         |
\*---------------------------------------------------------*/
```

### Git Workflow

- **Linear history** - use `git rebase` when updating, not `git merge`
- **Squash commits** before merge requests
- Do not submit merge requests from protected `master` branch
- Include co-author line in commits: `Co-Authored-By: Warp <agent@warp.dev>`

### Security Considerations

**WARNING**: OpenRGB interacts directly with hardware using reverse-engineered protocols. Risk of bricking hardware exists, though mitigation efforts are ongoing.

**udev Rules Required** - Linux systems need udev rules installed for proper I2C/SMBus and HID access without root. See `Documentation/SMBusAccess.md` and `Documentation/USBAccess.md`.

## Device Support

Over 800 RGB devices supported across categories:
- Motherboards (I2C/SMBus)
- DRAM modules (I2C/SMBus with SPD detection)
- GPUs (I2C/SMBus on PCI devices)
- Keyboards, mice, mousemats, headsets (USB HID)
- LED strips/ARGB controllers (USB HID)
- Coolers, fans (USB HID)
- Network-connected devices (Philips Hue, Nanoleaf, etc.)

Device implementations located in `Controllers/` with subdirectories per vendor/device family. See `README.md` for full list or visit https://openrgb.org/devices.html.

## Configuration Files

**Location**: `~/.config/OpenRGB/`

**OpenRGB.json** - Application settings (autostart, profiles, suspend/resume, network, UI preferences)
**Profiles** - `*.orp` files containing saved RGB configurations
**Logs** - `logs/` directory with timestamped log files

## Known Issues and Fixes

### Profile Loading Race Condition (FIXED)

**Problem**: USB HID devices would fail to apply profiles at boot ~50% of the time, particularly Aura Addressable zones. Hardware would remain in default rainbow pattern. This also affected resume-from-sleep scenarios.

**Root Cause**: `ProfileManager::LoadDeviceFromListWithOptions()` loaded profile data into controller's internal state but never called `UpdateMode()` to write to hardware. Hardware updates only occurred when GUI called `UpdateDevice()`, which happened after USB initialization timing window.

**Initial Fix**: Added `load_controller->UpdateMode()` at line 379 in `ProfileManager.cpp` after loading profile settings. This sets the `CallFlag_UpdateMode` flag for the device thread to process.

**Additional Fix**: The initial fix improved reliability but still had intermittent failures on resume from sleep. Root cause was that `UpdateMode()` only sets a flag (`CallFlag_UpdateMode = true`) which is processed asynchronously by the device thread, unlike `UpdateLEDs()` which both sets a flag AND calls `SignalUpdate()` to immediately wake up listeners. During resume, rapid successive calls to `UpdateMode()` from ProfileManager and then GUI's `UpdateDevice()` created a race condition where:
- The flag might not be processed before being set again
- USB devices waking from sleep might not be ready when the flag is first processed
- No immediate synchronization ensured the hardware write happened deterministically

**Complete Fix** (ProfileManager.cpp lines 379-380):
```cpp
load_controller->UpdateMode();
load_controller->SignalUpdate();
```

This ensures the device thread processes the mode update immediately and synchronously, giving USB devices proper timing after sleep resume. This matches the pattern used by `UpdateLEDs()` in RGBController.cpp.

### Autostart and Suspend/Resume Configuration

**Critical Requirement**: For suspend/resume to work on Linux, OpenRGB must remain running. The `~/.config/autostart/OpenRGB.desktop` file should NOT include `--profile` argument (which causes OpenRGB to exit after loading profile). OpenRGB's internal AutoStart and Resume settings handle profile loading while keeping the process alive to receive DBus signals.

**Proper Setup Steps**:
1. Configure via OpenRGB GUI Settings:
   - AutoStart Tab: Enable "Start at login" and "Load profile", select profile
   - User Interface Tab: Enable "Set profile on resume", select profile
2. Verify `~/.config/autostart/OpenRGB.desktop` has `Exec=/path/to/openrgb` (NO `--profile` argument)
3. Remove duplicate/old autostart entries from previous installations

**Common Mistakes**:
- Using `--profile` in autostart causes OpenRGB to exit after loading, preventing suspend/resume
- Multiple autostart entries cause conflicts and zombie processes
- Correct approach: Let OpenRGB manage profile loading internally while staying running

**Configuration File Structure** (`~/.config/OpenRGB/OpenRGB.json`):
```json
{
  "AutoStart": {
    "enabled": true,
    "profile": "ProfileName",
    "setprofile": true
  },
  "UserInterface": {
    "autoload_profiles": {
      "resume_profile": {
        "enabled": true,
        "name": "ProfileName"
      }
    }
  }
}
```

**Code Flow**:
- `SuspendResume_Linux_FreeBSD.cpp`: Implements DBus signal handling
- `OpenRGBDialog.cpp`: `OnResume()` method at lines 1226-1233 loads profile
- `OpenRGBSettingsPage.cpp`: UI for configuring autostart/resume settings

**Troubleshooting**:
- Check process is running (not zombie): `ps aux | grep openrgb | grep -v grep`
- Verify autostart file: `cat ~/.config/autostart/OpenRGB.desktop`
- Check resume settings: `jq '.UserInterface.autoload_profiles.resume_profile' ~/.config/OpenRGB/OpenRGB.json`
- Verify systemd signals: `journalctl --since "1 hour ago" | grep -i "suspend\|resume"`
- Check OpenRGB logs: `~/.config/OpenRGB/logs/`

## Additional Resources

**Documentation** (`Documentation/`)
- `Compiling.md` - Build instructions for all platforms
- `RGBControllerAPI.md` - Detailed API for implementing new device support
- `OpenRGBSDK.md` - Network SDK protocol documentation
- `SMBusAccess.md` / `USBAccess.md` - Linux setup for device access
- `UdevRules.md` - udev rules installation

**External Links**
- GitLab: https://gitlab.com/CalcProgrammer1/OpenRGB
- Website: https://openrgb.org
- Discord: https://discord.gg/AQwjJPY
- Wiki: https://gitlab.com/OpenRGBDevelopers/OpenRGB-Wiki

## Project Goals

OpenRGB aims to provide unified RGB control across all manufacturers, platforms (Windows/Linux/macOS), and device types through a single application. No proprietary manufacturer software required. Open source, no telemetry, no accounts.
