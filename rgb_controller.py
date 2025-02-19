#!/usr/bin/env python3

"""
RGB Controller using OpenRGB

This script allows controlling RGB devices through the OpenRGB SDK.
It provides functionality to set custom color profiles for various RGB devices connected to the system.

Features:
- Basic RGB control for all devices
- Zone-specific RGB control for devices with multiple zones
- Support for addressable LED strips
- Gradient pattern generation for addressable LED zones
- Special support for ASUS TUF GAMING Z790-PRO WIFI motherboard
- Various effects including solid colors, breathing, and rainbow patterns

Example usage for addressable LED zones:
    controller = RGBController()
    controller.connect()

    # Get zones for a device
    zones = controller.get_device_zones(device_index)

    # Apply gradient pattern to a zone
    controller.apply_gradient_to_zone(
        device_index,
        zone_index,
        (255, 0, 0),    # Start color (red)
        (0, 0, 255)     # End color (blue)
    )
"""

from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType
import time
import sys

class RGBController:
    def __init__(self, ip='127.0.0.1', port=6742):
        """
        Initialize the RGB Controller.

        Args:
            ip (str): IP address of the OpenRGB server (default: '127.0.0.1')
            port (int): Port number of the OpenRGB server (default: 6742)
        """
        self.ip = ip
        self.port = port
        self.client = None
        self.connected = False

    def connect(self):
        """Establish connection to the OpenRGB server."""
        try:
            self.client = OpenRGBClient(self.ip, self.port, name='RGB Controller')
            self.connected = True
            print(f"Successfully connected to OpenRGB server at {self.ip}:{self.port}")
        except Exception as e:
            print(f"Failed to connect to OpenRGB server: {str(e)}")
            self.connected = False

    def get_devices(self):
        """
        Get list of available RGB devices.

        Returns:
            list: List of available RGB devices
        """
        if not self.connected:
            print("Not connected to OpenRGB server")
            return []
        return self.client.devices

    def get_device_zones(self, device_index):
        """
        Get list of zones for a specific device.

        Args:
            device_index (int): Index of the device

        Returns:
            list: List of zones for the specified device
        """
        if not self.connected:
            print("Not connected to OpenRGB server")
            return []

        if 0 <= device_index < len(self.client.devices):
            return self.client.devices[device_index].zones
        else:
            print(f"Invalid device index: {device_index}")
            return []

    def set_zone_color(self, device_index, zone_index, color):
        """
        Set a specific color for a zone.

        Args:
            device_index (int): Index of the device
            zone_index (int): Index of the zone
            color (tuple): RGB color values as (red, green, blue)
        """
        if not self.connected:
            print("Not connected to OpenRGB server")
            return

        try:
            device = self.client.devices[device_index]
            if 0 <= zone_index < len(device.zones):
                rgb_color = RGBColor(color[0], color[1], color[2])
                device.zones[zone_index].set_color(rgb_color)
                print(f"Set color {color} for zone {zone_index} of device {device.name}")
            else:
                print(f"Invalid zone index: {zone_index}")
        except Exception as e:
            print(f"Error setting zone color: {str(e)}")

    def set_zone_leds(self, device_index, zone_index, colors):
        """
        Set individual LED colors for an addressable zone.

        Args:
            device_index (int): Index of the device
            zone_index (int): Index of the zone
            colors (list): List of RGB color tuples for each LED
        """
        if not self.connected:
            print("Not connected to OpenRGB server")
            return

        try:
            device = self.client.devices[device_index]
            if 0 <= zone_index < len(device.zones):
                zone = device.zones[zone_index]
                if len(colors) == len(zone.leds):
                    rgb_colors = [RGBColor(r, g, b) for r, g, b in colors]
                    zone.set_colors(rgb_colors)
                    print(f"Set LED colors for zone {zone_index} of device {device.name}")
                else:
                    print(f"Number of colors ({len(colors)}) doesn't match number of LEDs ({len(zone.leds)})")
            else:
                print(f"Invalid zone index: {zone_index}")
        except Exception as e:
            print(f"Error setting zone LED colors: {str(e)}")

    def generate_gradient_colors(self, start_color, end_color, steps):
        """
        Generate a list of colors forming a gradient.

        Args:
            start_color (tuple): Starting RGB color
            end_color (tuple): Ending RGB color
            steps (int): Number of color steps in the gradient

        Returns:
            list: List of RGB color tuples forming the gradient
        """
        colors = []
        for i in range(steps):
            factor = i / (steps - 1)
            r = int(start_color[0] + (end_color[0] - start_color[0]) * factor)
            g = int(start_color[1] + (end_color[1] - start_color[1]) * factor)
            b = int(start_color[2] + (end_color[2] - start_color[2]) * factor)
            colors.append((r, g, b))
        return colors

    def apply_gradient_to_zone(self, device_index, zone_index, start_color, end_color):
        """
        Apply a gradient pattern to an addressable LED zone.

        Args:
            device_index (int): Index of the device
            zone_index (int): Index of the zone
            start_color (tuple): Starting RGB color for the gradient
            end_color (tuple): Ending RGB color for the gradient
        """
        if not self.connected:
            print("Not connected to OpenRGB server")
            return

        try:
            device = self.client.devices[device_index]
            if 0 <= zone_index < len(device.zones):
                zone = device.zones[zone_index]
                led_count = len(zone.leds)
                if led_count > 1:
                    colors = self.generate_gradient_colors(start_color, end_color, led_count)
                    self.set_zone_leds(device_index, zone_index, colors)
                else:
                    print(f"Zone {zone_index} doesn't have addressable LEDs")
            else:
                print(f"Invalid zone index: {zone_index}")
        except Exception as e:
            print(f"Error applying gradient: {str(e)}")

    def set_color(self, color, device_index=None):
        """
        Set a specific color for one or all devices.

        Args:
            color (tuple): RGB color values as (red, green, blue)
            device_index (int, optional): Index of the device to control. If None, applies to all devices.
        """
        if not self.connected:
            print("Not connected to OpenRGB server")
            return

        try:
            rgb_color = RGBColor(color[0], color[1], color[2])

            if device_index is not None:
                if 0 <= device_index < len(self.client.devices):
                    self.client.devices[device_index].set_color(rgb_color)
                    print(f"Set color {color} for device {self.client.devices[device_index].name}")
                else:
                    print(f"Invalid device index: {device_index}")
            else:
                for device in self.client.devices:
                    device.set_color(rgb_color)
                print(f"Set color {color} for all devices")
        except Exception as e:
            print(f"Error setting color: {str(e)}")

    def apply_rainbow_effect(self, duration=5, steps=50):
        """
        Apply a rainbow effect to all devices.

        Args:
            duration (int): Duration of one complete cycle in seconds
            steps (int): Number of color steps in the rainbow
        """
        if not self.connected:
            print("Not connected to OpenRGB server")
            return

        try:
            import colorsys
            sleep_time = duration / steps

            for i in range(steps):
                # Convert HSV to RGB (hue ranges from 0 to 1)
                rgb = colorsys.hsv_to_rgb(i/steps, 1.0, 1.0)
                # Convert to 0-255 range
                color = tuple(int(x * 255) for x in rgb)
                self.set_color(color)
                time.sleep(sleep_time)
        except Exception as e:
            print(f"Error applying rainbow effect: {str(e)}")

    def apply_breathing_effect(self, color, duration=2, steps=20):
        """
        Apply a breathing effect with a specific color.

        Args:
            color (tuple): Base RGB color for breathing effect
            duration (int): Duration of one breath cycle in seconds
            steps (int): Number of brightness steps
        """
        if not self.connected:
            print("Not connected to OpenRGB server")
            return

        try:
            sleep_time = duration / (steps * 2)

            # Breathing up
            for i in range(steps):
                factor = i / steps
                current_color = tuple(int(c * factor) for c in color)
                self.set_color(current_color)
                time.sleep(sleep_time)

            # Breathing down
            for i in range(steps, 0, -1):
                factor = i / steps
                current_color = tuple(int(c * factor) for c in color)
                self.set_color(current_color)
                time.sleep(sleep_time)
        except Exception as e:
            print(f"Error applying breathing effect: {str(e)}")

def main():
    """Main function to demonstrate RGB controller functionality."""
    # Initialize the controller
    controller = RGBController()
    controller.connect()

    if not controller.connected:
        sys.exit(1)

    # Print available devices
    devices = controller.get_devices()
    print("\nAvailable devices:")
    for i, device in enumerate(devices):
        print(f"{i}: {device.name}")
        # Print zones for each device
        zones = controller.get_device_zones(i)
        if zones:
            print(f"  Zones for {device.name}:")
            for j, zone in enumerate(zones):
                print(f"    {j}: {zone.name} ({len(zone.leds)} LEDs)")

    # Look for ASUS TUF GAMING Z790-PRO WIFI
    asus_device_index = None
    for i, device in enumerate(devices):
        if "ASUS TUF GAMING Z790-PRO WIFI" in device.name:
            asus_device_index = i
            break

    if asus_device_index is not None:
        print(f"\nFound ASUS TUF GAMING Z790-PRO WIFI at index {asus_device_index}")

        # Get zones for the ASUS motherboard
        zones = controller.get_device_zones(asus_device_index)

        # Find the addressable LED strip zone
        strip_zone_index = None
        for i, zone in enumerate(zones):
            if zone.name == "Aura Addressable 2":  # todo is there a better way?
                strip_zone_index = i
                break

        if strip_zone_index is not None:
            print(f"\nDemonstrating gradient effect on LED strip (zone {strip_zone_index})...")



            # Apply a rainbow gradient to the LED strip
            controller.apply_gradient_to_zone(
                asus_device_index,
                strip_zone_index,
                
                (200, 0, 128), # Start with purple
                (255, 165, 0)  # End with orange
            )
            time.sleep(2)
            
            

            # Apply another gradient pattern
            controller.apply_gradient_to_zone(
                asus_device_index,
                strip_zone_index,
                (0, 255, 0),    # Start with green
                (255, 0, 255)   # End with purple
            )
            time.sleep(2)

    # Example usage of other effects
    print("\nDemonstrating other effects:")

    # Set solid red color
    print("\nSetting solid red color...")
    controller.set_color((255, 0, 0))
    time.sleep(2)

    # Apply breathing effect with blue color
    print("\nApplying breathing effect with blue color...")
    controller.apply_breathing_effect((0, 0, 255))

    # Apply rainbow effect
    print("\nApplying rainbow effect...")
    controller.apply_rainbow_effect()

if __name__ == "__main__":
    main()
