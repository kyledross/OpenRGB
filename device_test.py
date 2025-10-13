from openrgb import OpenRGBClient
from openrgb.utils import DeviceType

try:
    client = OpenRGBClient()
    
    print(f"Total devices found: {len(client.devices)}")
    
    # Check specific device types
    motherboards = client.get_devices_by_type(DeviceType.MOTHERBOARD)
    drams = client.get_devices_by_type(DeviceType.DRAM)
    
    print(f"Motherboard devices: {len(motherboards)}")
    print(f"DRAM devices: {len(drams)}")
    
    # List all devices
    for i, device in enumerate(client.devices):
        print(f"Device {i}: {device.name} (Type: {device.type})")
        print(f"  Zones: {len(device.zones)}")
        for j, zone in enumerate(device.zones):
            print(f"    Zone {j}: {zone.name} ({len(zone.leds)} LEDs)")
    
    client.disconnect()
    
except Exception as e:
    print(f"Error: {e}")