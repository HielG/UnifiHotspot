import requests
import os
import sys
from mock_config import DEFAULT_CLIENT_MAC, DEFAULT_CLIENT_IP, DEFAULT_AP_MAC

# URL of the application
BASE_URL = "http://localhost:5000"

def simulate_client_connection():
    """Simulate a client connecting to the WiFi network and being redirected to the portal"""
    print("Simulating client connection...")
    
    # Prepare the URL parameters that would come from the UniFi controller
    params = {
        'id': DEFAULT_CLIENT_MAC,  # MAC address
        'ap': DEFAULT_AP_MAC,      # Access point MAC
        'splash': 'true'
    }
    
    # Make the request
    print(f"Connecting to {BASE_URL} with parameters: {params}")
    response = requests.get(BASE_URL, params=params)
    
    # Print the response status and URL
    print(f"Response status: {response.status_code}")
    print(f"Response URL: {response.url}")
    
    # Check if we were redirected to airtime selection
    if "airtime" in response.url:
        print("Successfully redirected to airtime selection!")
        print(f"Access the airtime selection page at: {response.url}")
    else:
        print(f"Not redirected to airtime selection. Response URL: {response.url}")
        print("Response content preview:", response.text[:200])
    
    return response.url

if __name__ == "__main__":
    # Run the simulation
    redirect_url = simulate_client_connection()
    
    # Print instructions for next steps
    print("\nNext steps:")
    print(f"1. Open {redirect_url} in your browser")
    print("2. Select an airtime option")
    print("3. Complete the mock payment process")
    print("4. Verify the voucher is automatically applied")