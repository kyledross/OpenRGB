#!/usr/bin/env python3
"""
Test script for setting RGB colors based on the desktop background.
This script demonstrates the full functionality of the background color extraction
and setting those colors on RGB devices.
"""

import logging
from rgb_controller_2 import set_my_colors

# Configure logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

def main():
    """Test setting RGB colors based on desktop background."""
    logging.info("Setting RGB colors based on desktop background...")
    
    try:
        # Call the main function to set colors on all devices
        set_my_colors()
        logging.info("Successfully set RGB colors based on desktop background")
    except Exception as e:
        logging.error(f"Error setting RGB colors: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())