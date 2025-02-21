from openrgb import OpenRGBClient
from openrgb.utils import RGBColor
import time


def create_dithered_gradient(color1, color2, steps):
    """
    Create a gradient where:
    - The first 25% is purely color1.
    - The last 25% is purely color2.
    - The middle 50% is a gradient transition between color1 and color2.
    Manage edge cases when steps < 4 by assigning LEDs directly to the two colors.
    """
    gradient = []

    if steps == 1:
        # Only 1 LED: Assign it color1
        gradient = [RGBColor(*color1)]
    elif steps == 2:
        # 2 LEDs: Assign 1 to color1 and 1 to color2
        gradient = [RGBColor(*color1), RGBColor(*color2)]
    elif steps == 3:
        # 3 LEDs: Gradual transition between colors
        gradient = [
            RGBColor(*color1),
            RGBColor(
                (color1[0] + color2[0]) // 2,
                (color1[1] + color2[1]) // 2,
                (color1[2] + color2[2]) // 2
            ),
            RGBColor(*color2)
        ]
    else:
        # Default case: Generate a full gradient for steps >= 4
        boundary_1 = steps // 4  # First 25%
        boundary_2 = steps * 3 // 4  # Last 25%

        for i in range(steps):
            if i < boundary_1:
                # First 25%, purely color1 (purple)
                r, g, b = color1
            elif i >= boundary_2:
                # Last 25%, purely color2 (orange)
                r, g, b = color2
            else:
                # Middle 50%, gradient transition
                ratio = (i - boundary_1) / max((boundary_2 - boundary_1 - 1), 1)  # Avoid division by zero
                r = int(color1[0] + (color2[0] - color1[0]) * ratio)
                g = int(color1[1] + (color2[1] - color1[1]) * ratio)
                b = int(color1[2] + (color2[2] - color1[2]) * ratio)

            gradient.append(RGBColor(r, g, b))

    return gradient


def main():
    # Connect to OpenRGB
    client = OpenRGBClient('localhost', 6742)

    # Ubuntu colors
    ubuntu_purple = (109, 2, 65)
    ubuntu_orange = (229, 25, 0)  # Hex #E95420

    # Find the Asus motherboard
    for device in client.devices:
        # Look for the addressable LED strip
        for zone in device.zones:
            # light strip
            num_leds = len(zone.leds)
            print(f"Found addressable zone: {zone.name} with {num_leds} LEDs")

            # Create the gradient
            colors = create_dithered_gradient(ubuntu_purple, ubuntu_orange, num_leds)

            # Set the colors
            zone.set_colors(colors)


if __name__ == "__main__":
    main()