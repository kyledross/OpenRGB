# OpenRGB Profile Gradient Script Documentation

## Overview
The `modify_profile_gradient.py` script modifies OpenRGB `.orp` profile files to create custom color gradients on specific LED zones. It was created to generate an Ubuntu-themed orange-to-purple gradient on the "Aura Addressable 2" LED strip.

## Location
- **Script**: `modify_profile_gradient.py` (in OpenRGB project directory)
- **Color definitions**: `~/Documents/Ubuntu RGB Colors Ubuntu.txt`
- **Profile directory**: `~/.config/OpenRGB/`

## How It Works

### Binary Profile Format
OpenRGB profiles are stored in binary `.orp` files with the following structure:
1. **Header**: 16 bytes "OPENRGB_PROFILE" + 4 bytes version number
2. **Controllers**: One or more device controller blocks, each containing:
   - Device metadata (name, vendor, description, serial, location)
   - Modes (lighting modes with parameters)
   - Zones (logical groupings of LEDs with names and LED counts)
   - LEDs (individual LED names)
   - Colors (4-byte RGBCOLOR values in `0x00BBGGRR` format)
   - LED alternate names (optional)
   - Flags

### Script Operation

#### 1. Profile Parsing
The script reads the binary profile and parses each controller:
- Navigates through the structured binary data using offsets
- Tracks zone information including LED ranges (e.g., Zone 2 has LEDs 34-65)
- Locates the colors array at the end of each controller

#### 2. Zone Identification
Finds the target zone by name ("Aura Addressable 2"):
- Maps zone LEDs to color array indices
- For the ASUS motherboard controller:
  - Zone 0 (Aura Mainboard): colors 0-1
  - Zone 1 (Aura Addressable 1): colors 2-33
  - Zone 2 (Aura Addressable 2): colors 34-65
  - Zone 3 (Aura Addressable 3): colors 66-97

#### 3. Color Gradient Application
Applies colors to the 32-LED strip (Aura Addressable 2) with this layout:

**Current Configuration:**
- **LEDs 0-12 (13 LEDs)**: Solid Ubuntu Orange `RGB(255, 13, 0)`
- **LEDs 13-21 (9 LEDs)**: Gradient from orange to purple
- **LEDs 22-26 (5 LEDs)**: Solid Ubuntu Purple `RGB(220, 0, 62)`
- **LEDs 27-31 (5 LEDs)**: Black `RGB(0, 0, 0)` (hidden behind fan)

#### 4. Color Interpolation
Uses **gamma-corrected RGB interpolation** for smooth, perceptually uniform transitions:
```python
# Convert to linear color space (gamma = 2.2)
r_linear = (r / 255.0) ** 2.2
# Interpolate in linear space
r_interp = r1_linear + (r2_linear - r1_linear) * fraction
# Convert back to sRGB
r_final = (r_interp ** (1.0 / 2.2)) * 255
```

This avoids dark or muddy colors in the middle of the gradient.

## Usage

### Basic Usage
Modify the UbuntuGradient profile:
```bash
cd ~/Projects/third_party_repos/OpenRGB
python3 modify_profile_gradient.py
```

### List Mode (Read-Only)
View devices and zones without modifying:
```bash
python3 modify_profile_gradient.py --list [ProfileName]

# Examples:
python3 modify_profile_gradient.py --list
python3 modify_profile_gradient.py --list UbuntuPurpleOrange
```

## Customization Guide

### Changing Colors
Edit lines 360-361 in `modify_profile_gradient.py`:
```python
ORANGE = 0x00000DFF  # Format: 0x00BBGGRR
PURPLE = 0x003E00DC
```

To convert RGB to hex format:
```
RGB(R, G, B) → 0x00BBGGRR
Example: RGB(255, 13, 0) → 0x00000DFF
         - RR = 0xFF (255)
         - GG = 0x0D (13)
         - BB = 0x00 (0)
```

### Changing Target Zone
Edit line 361 to target a different LED zone:
```python
TARGET_ZONE = "Aura Addressable 2"  # Change to your zone name
```

Use `--list` mode to see available zones.

### Adjusting Gradient Layout

#### Changing Visible LED Count
Edit line 296:
```python
visible_leds = 27  # Adjust this number (0-32)
```

#### Changing Gradient Proportions
Edit lines 299-300 to change the sections:
```python
# Current: 1/2 orange, 1/3 gradient, 1/6 purple
orange_section = visible_leds // 2        # First half solid orange
purple_section_start = visible_leds - (visible_leds // 6)  # Last 1/6 solid purple
```

Examples of alternative layouts:
```python
# More orange: 2/3 orange, 1/4 gradient, 1/12 purple
orange_section = (visible_leds * 2) // 3
purple_section_start = visible_leds - (visible_leds // 12)

# Equal thirds: 1/3 orange, 1/3 gradient, 1/3 purple
orange_section = visible_leds // 3
purple_section_start = (visible_leds * 2) // 3

# Mostly gradient: 1/6 orange, 2/3 gradient, 1/6 purple
orange_section = visible_leds // 6
purple_section_start = visible_leds - (visible_leds // 6)
```

### Targeting Different Profile
Edit lines 377-378:
```python
input_file = config_dir / "UbuntuGradient.orp"  # Source profile
output_file = config_dir / "UbuntuGradient.orp"  # Destination profile
```

**WARNING**: The script overwrites the output file. Make backups before experimenting.

## Technical Details

### Color Format
OpenRGB uses 32-bit colors in little-endian format:
- **Byte order**: `0x00BBGGRR`
- **Example**: Orange RGB(255, 13, 0) = `0x00000DFF`

### Gamma Correction
The script uses gamma correction (γ = 2.2) to interpolate colors in linear space:
- **Purpose**: Human perception of brightness is non-linear
- **Effect**: Smoother gradients without dark spots in the middle
- **Alternative**: Set gamma to 1.0 in the code for linear RGB interpolation

### Profile Version
The script supports OpenRGB profile version 5, which includes:
- Protocol version ≥ 5 features (LED alternate names, zone flags, controller flags)
- Backward compatible with reading older versions

## Troubleshooting

### Profile Not Modified
- Check that the target zone name matches exactly (case-sensitive)
- Use `--list` mode to verify zone names
- Ensure the profile exists in `~/.config/OpenRGB/`

### Colors Look Wrong
- Verify color values are in `0x00BBGGRR` format (not `0x00RRGGBB`)
- Check gamma correction value (line 84) - should be 2.2 for most cases
- Ensure gradient section has enough LEDs (minimum 2 for smooth transition)

### Script Errors
- **"unpack_from requires a buffer"**: Profile format may have changed
- **"Invalid profile header"**: Wrong file type or corrupted profile
- **File not found**: Check profile name and path

## Backup and Safety

### Creating Backups
Before running the script:
```bash
cp ~/.config/OpenRGB/UbuntuGradient.orp ~/.config/OpenRGB/UbuntuGradient.orp.backup
```

### Restoring Original
OpenRGB stores profiles you can re-save:
1. Load the original profile in OpenRGB GUI
2. Save it again to restore the `.orp` file
3. Or restore from backup: `cp UbuntuGradient.orp.backup UbuntuGradient.orp`

## Related Files
- `~/Documents/Ubuntu RGB Colors Ubuntu.txt` - Color definitions
- `~/.config/OpenRGB/UbuntuPurpleOrange.orp` - Original solid-color profile
- `~/.config/OpenRGB/UbuntuGradient.orp` - Gradient profile (output)

## Future Enhancements

Potential improvements for the script:
1. **Command-line arguments** for colors, zone name, and proportions
2. **Multiple zone support** (apply gradient to multiple zones)
3. **Gradient direction** (reverse gradient, start from purple)
4. **Preset layouts** (predefined gradient patterns)
5. **HSV interpolation option** (for rainbow gradients)
6. **Profile validation** (check before writing)
7. **Interactive mode** (adjust settings without editing code)

## Example Workflow

1. **Check current zones**:
   ```bash
   python3 modify_profile_gradient.py --list UbuntuGradient
   ```

2. **Edit colors** (if needed):
   ```python
   ORANGE = 0x00000DFF  # RGB(255, 13, 0)
   PURPLE = 0x003E00DC  # RGB(220, 0, 62)
   ```

3. **Adjust layout** (if needed):
   ```python
   visible_leds = 27  # Visible LEDs
   ```

4. **Run script**:
   ```bash
   python3 modify_profile_gradient.py
   ```

5. **Load in OpenRGB**:
   - Open OpenRGB application
   - Load "UbuntuGradient" profile
   - Verify gradient appearance

## Notes

- The script modifies profiles in-place by default
- LEDs are 0-indexed (LED 0 is the first LED)
- Zone LED indices are relative to the zone, not the entire device
- The motherboard controller aggregates multiple zones into one color array
- Hidden LEDs are set to black (0x00000000) to prevent light bleeding
