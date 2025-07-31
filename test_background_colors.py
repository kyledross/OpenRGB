#!/usr/bin/env python3
"""
Test script for the background color extraction functionality.
This script tests the set_background_colors method and prints the results.
"""

import logging
from rgb_controller_2 import set_background_colors, RGBColor

# Configure logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

def main():
    """Test the background color extraction functionality."""
    logging.info("Testing background color extraction...")
    
    try:
        # Get the background colors
        colors = set_background_colors()
        
        # Print the results
        logging.info("Successfully extracted background colors:")
        for i, color in enumerate(colors, 1):
            logging.info(f"Color {i}: RGB({color.red}, {color.green}, {color.blue})")
        
        # Print color values in hex format for better visualization
        logging.info("Colors in hex format:")
        for i, color in enumerate(colors, 1):
            hex_color = f"#{color.red:02x}{color.green:02x}{color.blue:02x}"
            logging.info(f"Color {i}: {hex_color}")
            
    except Exception as e:
        logging.error(f"Error testing background colors: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())