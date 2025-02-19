# RGB Controller

A Python program to control RGB devices using the OpenRGB SDK. This program allows you to set custom color profiles and apply various effects to your RGB devices.

## Features

- Connect to OpenRGB server
- Control individual or all RGB devices
- Set solid colors
- Apply rainbow effect
- Apply breathing effect
- List all available RGB devices

## Prerequisites

- Python 3.6 or higher
- OpenRGB software installed and running
- OpenRGB server enabled (default port: 6742)

## Installation

1. Clone this repository:
```bash
git clone https://github.com/yourusername/rgb-controller.git
cd rgb-controller
```

2. Install the required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

1. Make sure the OpenRGB software is running with the SDK server enabled

2. Run the program:
```bash
python rgb_controller.py
```

The program will:
1. Connect to the OpenRGB server
2. Display all available RGB devices
3. Demonstrate various effects:
   - Solid red color
   - Breathing effect with blue color
   - Rainbow effect
   - Solid green color on the first device

## Custom Usage

You can import the RGBController class in your own scripts:

```python
from rgb_controller import RGBController

# Initialize the controller
controller = RGBController()
controller.connect()

# Set a specific color (RGB values from 0-255)
controller.set_color((255, 0, 0))  # Red

# Apply breathing effect
controller.apply_breathing_effect((0, 0, 255))  # Blue

# Apply rainbow effect
controller.apply_rainbow_effect()
```

## Troubleshooting

1. Make sure OpenRGB is running and the SDK server is enabled
2. Default server address is 127.0.0.1:6742
3. Check if your RGB devices are recognized by OpenRGB

## License

This project is licensed under the MIT License - see the LICENSE file for details.