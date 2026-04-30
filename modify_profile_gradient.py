#!/usr/bin/env python3
"""
Modify OpenRGB profile to create a gradient on Aura Addressable 2 device.
Reads UbuntuGradient.orp profile and modifies LED colors to create an orange-to-purple gradient.
"""

import struct
import sys
from pathlib import Path

PROFILE_HEADER = b"OPENRGB_PROFILE\x00"

def read_string(data, offset):
    """Read a null-terminated string with 2-byte length prefix."""
    str_len = struct.unpack_from('<H', data, offset)[0]
    offset += 2
    string = data[offset:offset+str_len-1].decode('utf-8', errors='ignore')
    offset += str_len
    return string, offset

def write_string(string):
    """Write a null-terminated string with 2-byte length prefix."""
    encoded = string.encode('utf-8') + b'\x00'
    return struct.pack('<H', len(encoded)) + encoded

def rgb_to_hsv(r, g, b):
    """Convert RGB (0-255) to HSV (H: 0-360, S: 0-1, V: 0-1)."""
    r, g, b = r / 255.0, g / 255.0, b / 255.0
    max_c = max(r, g, b)
    min_c = min(r, g, b)
    delta = max_c - min_c
    
    # Hue
    if delta == 0:
        h = 0
    elif max_c == r:
        h = 60 * (((g - b) / delta) % 6)
    elif max_c == g:
        h = 60 * (((b - r) / delta) + 2)
    else:
        h = 60 * (((r - g) / delta) + 4)
    
    # Saturation
    s = 0 if max_c == 0 else delta / max_c
    
    # Value
    v = max_c
    
    return h, s, v

def hsv_to_rgb(h, s, v):
    """Convert HSV (H: 0-360, S: 0-1, V: 0-1) to RGB (0-255)."""
    c = v * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = v - c
    
    if h < 60:
        r, g, b = c, x, 0
    elif h < 120:
        r, g, b = x, c, 0
    elif h < 180:
        r, g, b = 0, c, x
    elif h < 240:
        r, g, b = 0, x, c
    elif h < 300:
        r, g, b = x, 0, c
    else:
        r, g, b = c, 0, x
    
    return int((r + m) * 255), int((g + m) * 255), int((b + m) * 255)

def interpolate_color_rgb(color1, color2, fraction):
    """Interpolate between two colors using RGB with gamma correction for better perceptual blending."""
    # Extract RGB from 0x00BBGGRR format
    r1 = color1 & 0xFF
    g1 = (color1 >> 8) & 0xFF
    b1 = (color1 >> 16) & 0xFF
    
    r2 = color2 & 0xFF
    g2 = (color2 >> 8) & 0xFF
    b2 = (color2 >> 16) & 0xFF
    
    # Apply gamma correction (convert to linear space)
    gamma = 2.2
    r1_lin = (r1 / 255.0) ** gamma
    g1_lin = (g1 / 255.0) ** gamma
    b1_lin = (b1 / 255.0) ** gamma
    
    r2_lin = (r2 / 255.0) ** gamma
    g2_lin = (g2 / 255.0) ** gamma
    b2_lin = (b2 / 255.0) ** gamma
    
    # Interpolate in linear space
    r_lin = r1_lin + (r2_lin - r1_lin) * fraction
    g_lin = g1_lin + (g2_lin - g1_lin) * fraction
    b_lin = b1_lin + (b2_lin - b1_lin) * fraction
    
    # Convert back to sRGB space
    r = int((r_lin ** (1.0 / gamma)) * 255)
    g = int((g_lin ** (1.0 / gamma)) * 255)
    b = int((b_lin ** (1.0 / gamma)) * 255)
    
    # Clamp values
    r = max(0, min(255, r))
    g = max(0, min(255, g))
    b = max(0, min(255, b))
    
    return (b << 16) | (g << 8) | r

def parse_and_modify_profile(input_path, output_path, target_zone_name, orange_color, purple_color, write_output=True):
    """Parse OpenRGB profile and modify specified zone colors to create gradient."""
    
    with open(input_path, 'rb') as f:
        data = f.read()
    
    offset = 0
    
    # Read header
    header = data[offset:offset+16]
    if header != PROFILE_HEADER:
        print(f"Invalid profile header: {header}")
        return False
    offset += 16
    
    # Read version
    version = struct.unpack_from('<I', data, offset)[0]
    print(f"Profile version: {version}")
    offset += 4
    
    output_data = bytearray(data[:offset])
    
    # Parse controllers
    device_count = 0
    while offset < len(data):
        controller_start = offset
        
        # Read controller size
        controller_size = struct.unpack_from('<I', data, offset)[0]
        print(f"\nController {device_count}: size={controller_size} bytes")
        
        # Extract controller data
        controller_data = bytearray(data[offset:offset+controller_size])
        
        ptr = 4  # Skip size field
        
        # Device type
        device_type = struct.unpack_from('<I', controller_data, ptr)[0]
        ptr += 4
        
        # Device name
        device_name, ptr = read_string(controller_data, ptr)
        print(f"  Device: {device_name}")
        
        # Vendor (version >= 1)
        if version >= 1:
            vendor, ptr = read_string(controller_data, ptr)
        
        # Description
        description, ptr = read_string(controller_data, ptr)
        
        # Version string
        version_str, ptr = read_string(controller_data, ptr)
        
        # Serial
        serial, ptr = read_string(controller_data, ptr)
        
        # Location
        location, ptr = read_string(controller_data, ptr)
        
        # Number of modes
        num_modes = struct.unpack_from('<H', controller_data, ptr)[0]
        ptr += 2
        
        # Active mode
        active_mode = struct.unpack_from('<i', controller_data, ptr)[0]
        ptr += 4
        
        # Parse modes
        for mode_idx in range(num_modes):
            mode_name, ptr = read_string(controller_data, ptr)
            
            ptr += 4  # mode value
            ptr += 4  # mode flags
            ptr += 4  # speed_min
            ptr += 4  # speed_max
            
            if version >= 3:
                ptr += 4  # brightness_min
                ptr += 4  # brightness_max
            
            ptr += 4  # colors_min
            ptr += 4  # colors_max
            ptr += 4  # speed
            
            if version >= 3:
                ptr += 4  # brightness
            
            ptr += 4  # direction
            ptr += 4  # color_mode
            
            num_mode_colors = struct.unpack_from('<H', controller_data, ptr)[0]
            ptr += 2
            
            # Skip mode colors
            ptr += num_mode_colors * 4
        
        # Number of zones
        num_zones = struct.unpack_from('<H', controller_data, ptr)[0]
        ptr += 2
        
        # Parse zones and track LED ranges
        zones_info = []
        cumulative_leds = 0
        for zone_idx in range(num_zones):
            zone_name, ptr = read_string(controller_data, ptr)
            zone_start_ptr = ptr - len(zone_name) - 3
            
            zone_type = struct.unpack_from('<I', controller_data, ptr)[0]
            ptr += 4  # zone type
            leds_min = struct.unpack_from('<I', controller_data, ptr)[0]
            ptr += 4  # leds_min
            leds_max = struct.unpack_from('<I', controller_data, ptr)[0]
            ptr += 4  # leds_max
            leds_count = struct.unpack_from('<I', controller_data, ptr)[0]
            ptr += 4  # leds_count
            
            zones_info.append({
                'name': zone_name,
                'leds_count': leds_count,
                'led_start': cumulative_leds,
                'led_end': cumulative_leds + leds_count
            })
            cumulative_leds += leds_count
            
            print(f"    Zone {zone_idx}: {zone_name} (LEDs: {leds_count}, color indices: {zones_info[-1]['led_start']}-{zones_info[-1]['led_end']-1})")
            
            # Matrix length
            matrix_len = struct.unpack_from('<H', controller_data, ptr)[0]
            ptr += 2
            ptr += matrix_len
            
            # Segments (version >= 4)
            if version >= 4:
                num_segments = struct.unpack_from('<H', controller_data, ptr)[0]
                ptr += 2
                
                for seg_idx in range(num_segments):
                    seg_name, ptr = read_string(controller_data, ptr)
                    ptr += 4  # type
                    ptr += 4  # start_idx
                    ptr += 4  # leds_count
            
            # Zone flags (version >= 5)
            if version >= 5:
                ptr += 4
        
        # Number of LEDs
        num_leds = struct.unpack_from('<H', controller_data, ptr)[0]
        ptr += 2
        
        # Parse LEDs
        for led_idx in range(num_leds):
            led_name, ptr = read_string(controller_data, ptr)
            ptr += 4  # LED value
        
        # Number of colors
        colors_offset = ptr
        num_colors = struct.unpack_from('<H', controller_data, ptr)[0]
        print(f"  Number of LEDs/colors: {num_colors}")
        ptr += 2
        
        # Find target zone in this device
        target_zone = None
        for zone_info in zones_info:
            if zone_info['name'] == target_zone_name:
                target_zone = zone_info
                break
        
        # Modify colors for target zone
        if target_zone:
            print(f"  *** Modifying colors for zone '{target_zone_name}' ***")
            print(f"  Creating gradient from orange (0x{orange_color:08X}) to purple (0x{purple_color:08X})")
            print(f"  Affecting color indices {target_zone['led_start']} to {target_zone['led_end']-1}")
        
        for color_idx in range(num_colors):
            current_color = struct.unpack_from('<I', controller_data, ptr)[0]
            
            if target_zone and target_zone['led_start'] <= color_idx < target_zone['led_end']:
                # This LED is in the target zone - apply gradient layout:
                # Visible portion is first 27 LEDs (increased by 3 from original 24)
                # Within visible: ~1/2 solid orange, ~1/3 gradient, ~1/6 solid purple
                # Remaining 5 LEDs: black (hidden behind fan)
                zone_led_idx = color_idx - target_zone['led_start']
                num_leds = target_zone['leds_count']
                
                visible_leds = 27  # First 27 LEDs are visible
                
                # Original correct layout:
                # LEDs 0-12: Orange section (13 LEDs) - physical START
                # LEDs 13-21: Gradient (9 LEDs) - middle transition
                # LEDs 22-26: Purple section (5 LEDs) - physical END of visible
                # LEDs 27-31: Hidden (black) - behind fan
                
                orange_section = 13
                purple_section_start = 22
                
                # Show all LED assignments for debugging
                r_current = current_color & 0xFF
                g_current = (current_color >> 8) & 0xFF
                b_current = (current_color >> 16) & 0xFF
                
                if zone_led_idx >= visible_leds:
                    # LEDs 27-31: Hidden (black) - behind fan
                    new_color = 0x00000000  # Black: RGB(0, 0, 0)
                elif zone_led_idx < orange_section:
                    # LEDs 0-12: Solid orange (13 LEDs)
                    new_color = orange_color
                elif zone_led_idx >= purple_section_start:
                    # LEDs 22-26: Solid purple (5 LEDs)
                    new_color = purple_color
                else:
                    # LEDs 13-21: Gradient (9 LEDs) from orange to purple
                    gradient_start = orange_section
                    gradient_end = purple_section_start
                    gradient_position = zone_led_idx - gradient_start
                    gradient_length = gradient_end - gradient_start
                    fraction = gradient_position / (gradient_length - 1) if gradient_length > 1 else 0
                    
                    # Apply power curve to make transition more visible
                    # Power of 2.0 makes it transition much faster from orange
                    fraction = fraction ** 2.0
                    
                    # Use gamma-corrected RGB interpolation
                    new_color = interpolate_color_rgb(orange_color, purple_color, fraction)
                
                # Write new color
                struct.pack_into('<I', controller_data, ptr, new_color)
                
                # Debug output for all LEDs
                r_new = new_color & 0xFF
                g_new = (new_color >> 8) & 0xFF
                b_new = (new_color >> 16) & 0xFF
                if zone_led_idx >= visible_leds:
                    section = "HIDDEN"
                elif zone_led_idx < orange_section:
                    section = "ORANGE"
                elif zone_led_idx >= purple_section_start:
                    section = "PURPLE"
                else:
                    section = "GRADIENT"
                print(f"    LED {zone_led_idx:2d}: {section:8s} RGB({r_new:3d}, {g_new:3d}, {b_new:3d})")
            # else: leave color unchanged
            ptr += 4
        
        # LED alternate names (version >= 5)
        if version >= 5:
            num_alt_names = struct.unpack_from('<H', controller_data, ptr)[0]
            ptr += 2
            
            for alt_idx in range(num_alt_names):
                alt_name, ptr = read_string(controller_data, ptr)
        
        # Controller flags (version >= 5)
        if version >= 5:
            ptr += 4
        
        # Add modified controller data to output
        output_data.extend(controller_data)
        
        offset += controller_size
        device_count += 1
    
    # Write modified profile
    if write_output:
        with open(output_path, 'wb') as f:
            f.write(output_data)
        print(f"\nModified profile written to: {output_path}")
    
    return True

def main():
    # Colors in 0x00BBGGRR format (0x00BBGGRR)
    # From ~/Documents/Ubuntu RGB Colors Ubuntu.txt:
    # Ubuntu Orange: RGB(255, 13, 0) = 0x00000DFF
    # Ubuntu Purple: RGB(220, 0, 62) = 0x003E00DC
    
    ORANGE = 0x00000DFF  # Ubuntu Orange: RGB(255, 13, 0)
    PURPLE = 0x003E00DC  # Ubuntu Purple: RGB(220, 0, 62)
    TARGET_ZONE = "Aura Addressable 2"
    
    # First, list all devices in profile if called with --list
    if len(sys.argv) > 1 and sys.argv[1] == "--list":
        config_dir = Path.home() / ".config" / "OpenRGB"
        input_file = config_dir / "UbuntuGradient.orp" if len(sys.argv) < 3 else config_dir / f"{sys.argv[2]}.orp"
        
        if not input_file.exists():
            print(f"Error: Profile not found: {input_file}")
            return 1
        
        print(f"Devices in profile:")
        parse_and_modify_profile(input_file, input_file, "__NO_MATCH__", ORANGE, PURPLE, write_output=False)
        return 0
    
    config_dir = Path.home() / ".config" / "OpenRGB"
    input_file = config_dir / "UbuntuGradient.orp"
    output_file = config_dir / "UbuntuGradient.orp"
    
    if not input_file.exists():
        print(f"Error: Profile not found: {input_file}")
        return 1
    
    print(f"Reading profile: {input_file}")
    success = parse_and_modify_profile(input_file, output_file, TARGET_ZONE, ORANGE, PURPLE)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
