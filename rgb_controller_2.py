from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType

import logging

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

def create_dithered_gradient(color1: RGBColor, color2: RGBColor, color3: RGBColor, steps):
    """
    Create a gradient where:
    - The first 33% is purely color1.
    - The last 33% is purely color3.
    - The middle 34% is a gradient transition split evenly between color1 to color2 and color2 to color3.
    Manage edge cases when steps < 4 by assigning LEDs directly to the three colors.
    """
    gradient = []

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

def set_my_colors():
    client = OpenRGBClient()

    logging.info(f"OpenRGB Setter: Setting motherboard")
    for i, motherboard in enumerate(client.get_devices_by_type(DeviceType.MOTHERBOARD)):
        set_device_leds(motherboard)

    # Set colors for all DRAM devices
    dram_devices = client.get_devices_by_type(DeviceType.DRAM)
    for i, dram in enumerate(dram_devices):
        logging.info(f"OpenRGB Setter: Setting DRAM{i}")
        set_device_leds(dram)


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

        if 'fedora' in dist:
            # set_gnome_colors(zone)
            # set_fedora_colors(zone)
            set_dot_matrix_colors(zone)
        elif 'ubuntu' in dist:
            set_ubuntu_colors(zone)
        else:
            blue = RGBColor(0, 0, 255)
            zone.set_colors(create_dithered_gradient(blue, blue, blue, len(zone.leds)))

def set_gnome_colors(zone):
    zone.set_colors(create_dithered_gradient(gnome_green, white, gnome_blue, len(zone.leds)))

def set_fedora_colors(zone):
    zone.set_colors(create_dithered_gradient(fedora_cyan, white, fedora_cyan, len(zone.leds)))

def set_ubuntu_colors(zone):
    zone.set_colors(create_dithered_gradient(ubuntu_purple, red, ubuntu_orange, len(zone.leds)))

def set_dot_matrix_colors(zone):
    zone.set_colors(create_dithered_gradient(dot_matrix_purple, dot_matrix_red, dot_matrix_yellow, len(zone.leds)))

