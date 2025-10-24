from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType

import logging
import time
import socket

# Ubuntu colors
ubuntu_purple = RGBColor(109, 2, 65)
ubuntu_orange = RGBColor(229, 25, 0)  # Hex #E95420
red = RGBColor(255, 0, 0)

# Fedora colors
# https://www.schemecolor.com/fedora-linux-logo-colors.php
fedora_cyan = RGBColor(5, 10, 180)
white = RGBColor(255, 255, 255)

# Gnome colors
gnome_green = RGBColor(46, 194, 126)
gnome_blue = RGBColor(52, 132, 228)

# Gnome dot matrix wallpaper colors
dot_matrix_purple = RGBColor(33, 32, 195)
dot_matrix_red = RGBColor(255, 20, 20)
dot_matrix_yellow = RGBColor(217, 194, 35)

def create_dithered_gradient(color1: RGBColor, color2: RGBColor, color3: RGBColor, steps, smooth: bool = True):
    """
    Create a gradient of length `steps` using three colors.

    Default behavior (smooth=False):
    - The first 33% is purely color1.
    - The last 33% is purely color3.
    - The middle 34% is a gradient transition split evenly between color1→color2 and color2→color3.
    - Edge cases when steps < 4 are handled by assigning LEDs directly to the three colors.

    Smooth behavior (smooth=True):
    - Blend continuously across the entire range:
      - From start to midpoint: color1→color2.
      - From midpoint to end: color2→color3.
    - Edge cases for very small `steps` still return a sensible result.
    """
    gradient = []

    # Guard against non-positive steps
    if steps <= 0:
        return gradient

    if smooth:
        # Continuous blend across the entire length
        if steps == 1:
            return [color1]
        if steps == 2:
            return [color1, color3]
        # For 3 or more, we create a piecewise linear blend with color2 at the midpoint
        mid = (steps - 1) / 2.0  # midpoint index (can be .5)
        for i in range(steps):
            if i <= mid:
                # Blend color1 -> color2
                ratio = (i / max(mid, 1e-9))
                r = int(color1.red + (color2.red - color1.red) * ratio)
                g = int(color1.green + (color2.green - color1.green) * ratio)
                b = int(color1.blue + (color2.blue - color1.blue) * ratio)
            else:
                # Blend color2 -> color3
                denom = max((steps - 1) - mid, 1e-9)
                ratio = (i - mid) / denom
                r = int(color2.red + (color3.red - color2.red) * ratio)
                g = int(color2.green + (color3.green - color2.green) * ratio)
                b = int(color2.blue + (color3.blue - color2.blue) * ratio)
            gradient.append(RGBColor(r, g, b))
        return gradient

    # Original dithered behavior
    if steps == 1:
        # Only 1 LED: Assign it color1
        gradient = [color1]
    elif steps == 2:
        # 2 LEDs: Assign 1 to color1 and 1 to color2
        gradient = [color1, color3]
    elif steps == 3:
        # 3 LEDs: Assign 1 to each color
        gradient = [
            color1,
            color2,
            color3
        ]
    else:
        # Default case: Generate a full gradient for steps >= 4
        boundary_1 = steps // 3  # First 33%
        boundary_2 = steps * 2 // 3  # Last 33%

        for i in range(steps):
            if i < boundary_1:
                # First 33%, purely color1
                r, g, b = color1.red, color1.green, color1.blue
            elif i >= boundary_2:
                # Last 33%, purely color3
                r, g, b = color3.red, color3.green, color3.blue
            else:
                # Middle 34%, gradient transition
                transition_half = (boundary_2 - boundary_1) // 2
                # noinspection DuplicatedCode
                if i < boundary_1 + transition_half:
                    # First half of transition: color1 to color2
                    ratio = (i - boundary_1) / max(transition_half, 1)
                    r = int(color1.red + (color2.red - color1.red) * ratio)
                    g = int(color1.green + (color2.green - color1.green) * ratio)
                    b = int(color1.blue + (color2.blue - color1.blue) * ratio)
                else:
                    # Second half of transition: color2 to color3
                    ratio = (i - (boundary_1 + transition_half)) / max(transition_half, 1)
                    r = int(color2.red + (color3.red - color2.red) * ratio)
                    g = int(color2.green + (color3.green - color2.green) * ratio)
                    b = int(color2.blue + (color3.blue - color2.blue) * ratio)

            gradient.append(RGBColor(r, g, b))

    return gradient

def create_openrgb_client_with_retry(max_retries=5, initial_delay=1):
    """
    Create OpenRGB client with exponential backoff retry logic.
    
    :param max_retries: Maximum number of connection attempts
    :param initial_delay: Initial delay between attempts in seconds
    :return: OpenRGBClient instance or None if all attempts fail
    """
    for attempt in range(max_retries):
        try:
            logging.info(f"OpenRGB Setter: Attempting to connect to OpenRGB server (attempt {attempt + 1}/{max_retries})")
            client = OpenRGBClient()
            logging.info("OpenRGB Setter: Successfully connected to OpenRGB server")
            return client
        except (ConnectionRefusedError, socket.error, OSError) as e:
            delay = initial_delay * (2 ** attempt)  # exponential backoff
            logging.warning(f"OpenRGB Setter: Connection attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                logging.info(f"OpenRGB Setter: Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                logging.error(f"OpenRGB Setter: Failed to connect after {max_retries} attempts")
        except Exception as e:
            logging.error(f"OpenRGB Setter: Unexpected error connecting to OpenRGB: {e}")
            break
    
    return None

def set_my_colors():
    client = create_openrgb_client_with_retry()
    
    if client is None:
        logging.error("OpenRGB Setter: Could not establish connection to OpenRGB server")
        return False
    
    try:
        logging.info(f"OpenRGB Setter: Setting motherboard")
        for i, motherboard in enumerate(client.get_devices_by_type(DeviceType.MOTHERBOARD)):
            set_device_leds(motherboard)

        # Set colors for all DRAM devices
        dram_devices = client.get_devices_by_type(DeviceType.DRAM)
        for i, dram in enumerate(dram_devices):
            logging.info(f"OpenRGB Setter: Setting DRAM{i}")
            set_device_leds(dram)
        
        logging.info("OpenRGB Setter: Successfully set all device colors")
        return True
        
    except Exception as e:
        logging.error(f"OpenRGB Setter: Error setting device colors: {e}")
        return False
    finally:
        try:
            client.disconnect()
        except Exception as e:
            logging.warning(f"OpenRGB Setter: Error disconnecting client: {e}")


def identify_device_and_zone(device, zone):
    """
    Identify a device and zone combination based on device name, zone name, and LED count.
    Returns a tuple: (device_name, zone_name, led_count)
    """
    return (device.name, zone.name, len(zone.leds))

def is_truncated_led_strip(device, zone):
    """
    Identify the specific 38-LED strip that should be truncated to 75%.
    This matches: ASUS TUF GAMING Z790-PRO WIFI motherboard, Aura Addressable 2 zone, 38 LEDs
    """
    device_id = identify_device_and_zone(device, zone)
    
    # Check for the specific 38-LED strip on motherboard's addressable header
    if (device.type == DeviceType.MOTHERBOARD and 
        "Aura Addressable" in zone.name and 
        len(zone.leds) == 38):
        logging.info(f"OpenRGB Setter: Identified truncated LED strip: {device_id}")
        return True
    return False

def set_device_leds(device):
    device.set_mode(mode="Direct")
    for zone in device.zones:
        # Check if running on Fedora or Ubuntu
        try:
            import distro
            dist = distro.id().lower()
        except ImportError:
            # Fallback to reading directly from os-release file
            try:
                with open("/etc/os-release") as f:
                    content = f.read().lower()
                    if "fedora" in content:
                        dist = "fedora"
                    elif "ubuntu" in content:
                        dist = "ubuntu"
                    else:
                        dist = "linux"
            except:
                dist = "linux"

        # Determine effective LED count (may be truncated for specific devices)
        effective_led_count = len(zone.leds)
        truncate_strip = is_truncated_led_strip(device, zone)
        
        if truncate_strip:
            # Truncate to 56% of the strip length
            effective_led_count = int(len(zone.leds) * 0.56)
            logging.info(f"OpenRGB Setter: Truncating {zone.name} from {len(zone.leds)} to {effective_led_count} LEDs")

        if 'fedora' in dist:
            set_dot_matrix_colors(zone, effective_led_count, truncate_strip)
        elif 'ubuntu' in dist:
            set_ubuntu_colors(zone, effective_led_count, truncate_strip)
        else:
            blue = RGBColor(0, 0, 255)
            colors = create_dithered_gradient(blue, blue, blue, effective_led_count)
            apply_colors_with_truncation(zone, colors, truncate_strip)

def apply_colors_with_truncation(zone, colors, truncate):
    """
    Apply colors to a zone, optionally filling remaining LEDs with black.
    
    :param zone: OpenRGB zone object
    :param colors: List of RGBColor objects to apply
    :param truncate: If True, fill remaining LEDs with black
    """
    if truncate and len(colors) < len(zone.leds):
        # Pad with black for the remaining LEDs
        black = RGBColor(0, 0, 0)
        full_colors = colors + [black] * (len(zone.leds) - len(colors))
        zone.set_colors(full_colors)
    else:
        zone.set_colors(colors)

def set_gnome_colors(zone, led_count=None, truncate=False):
    if led_count is None:
        led_count = len(zone.leds)
    colors = create_dithered_gradient(gnome_green, white, gnome_blue, led_count)
    apply_colors_with_truncation(zone, colors, truncate)

def set_fedora_colors(zone, led_count=None, truncate=False):
    if led_count is None:
        led_count = len(zone.leds)
    colors = create_dithered_gradient(fedora_cyan, white, fedora_cyan, led_count)
    apply_colors_with_truncation(zone, colors, truncate)

def set_ubuntu_colors(zone, led_count=None, truncate=False):
    if led_count is None:
        led_count = len(zone.leds)
    colors = create_dithered_gradient(ubuntu_purple, red, ubuntu_orange, led_count)
    apply_colors_with_truncation(zone, colors, truncate)

def set_dot_matrix_colors(zone, led_count=None, truncate=False):
    if led_count is None:
        led_count = len(zone.leds)
    colors = create_dithered_gradient(dot_matrix_purple, dot_matrix_red, dot_matrix_yellow, led_count)
    apply_colors_with_truncation(zone, colors, truncate)

