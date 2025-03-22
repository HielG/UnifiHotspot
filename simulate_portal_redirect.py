import os
import webbrowser
import argparse
from urllib.parse import urlencode

def simulate_redirect(mac=None, ip=None, ap=None):
    """Simulate a redirect from Unifi captive portal to our application"""
    # Use default values from mock_config if not provided
    if not mac:
        from mock_config import DEFAULT_CLIENT_MAC
        mac = DEFAULT_CLIENT_MAC
        
    if not ip:
        from mock_config import DEFAULT_CLIENT_IP
        ip = DEFAULT_CLIENT_IP
        
    if not ap:
        from mock_config import DEFAULT_AP_MAC
        ap = DEFAULT_AP_MAC
    
    # Build the URL parameters that would come from Unifi
    params = {
        'id': mac,  # MAC address
        'ap': ap,   # Access point MAC
        'splash': 'true'
    }
    
    query_string = urlencode(params)
    
    # Construct the full URL
    app_url = f"http://localhost:5000/?{query_string}"
    
    print(f"Simulating Unifi captive portal redirect with:")
    print(f"  MAC: {mac}")
    print(f"  IP: {ip}")
    print(f"  AP: {ap}")
    print(f"Opening URL: {app_url}")
    
    # Open the URL in the default browser
    webbrowser.open(app_url)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Simulate a Unifi captive portal redirect')
    parser.add_argument('--mac', help='Client MAC address (default from mock_config)')
    parser.add_argument('--ip', help='Client IP address (default from mock_config)')
    parser.add_argument('--ap', help='Access point MAC address (default from mock_config)')
    
    args = parser.parse_args()
    
    simulate_redirect(mac=args.mac, ip=args.ip, ap=args.ap)