import os
import signal
import subprocess
import sys
import time
import requests
from urllib.parse import urljoin

# Store subprocesses to allow for clean shutdown
processes = []

def start_mock_unifi():
    """Start the mock Unifi Controller"""
    print("Starting mock Unifi Controller on port 8443...")
    cmd = [sys.executable, "mock_unifi_controller.py"]
    proc = subprocess.Popen(cmd)
    processes.append(proc)
    return proc

def start_mock_gcash():
    """Start the mock GCash payment gateway"""
    print("Starting mock GCash payment gateway on port 8000...")
    cmd = [sys.executable, "mock_gcash_payment.py"]
    proc = subprocess.Popen(cmd)
    processes.append(proc)
    return proc

def start_main_app():
    """Start the main application with mock configuration"""
    print("Starting main application on port 5000...")
    env = os.environ.copy()
    env["MOCK_TESTING"] = "True"
    cmd = [sys.executable, "main.py"]
    proc = subprocess.Popen(cmd, env=env)
    processes.append(proc)
    return proc

def register_mock_client():
    """Register a mock client with the Unifi Controller"""
    from mock_config import DEFAULT_CLIENT_MAC, DEFAULT_CLIENT_IP, DEFAULT_AP_MAC
    
    print(f"Registering mock client: MAC={DEFAULT_CLIENT_MAC}, IP={DEFAULT_CLIENT_IP}")
    
    try:
        response = requests.post(
            urljoin("http://localhost:8443", "/register_client"),
            json={
                "mac": DEFAULT_CLIENT_MAC,
                "ip": DEFAULT_CLIENT_IP,
                "ap": DEFAULT_AP_MAC
            }
        )
        if response.status_code == 200:
            print("Mock client registered successfully")
        else:
            print(f"Failed to register mock client: {response.status_code} {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to mock Unifi Controller: {e}")

def signal_handler(sig, frame):
    """Handle signals to gracefully shut down all processes"""
    print("\nShutting down mock environment...")
    cleanup()
    sys.exit(0)

def cleanup():
    """Clean up all subprocesses"""
    for proc in processes:
        if proc.poll() is None:  # If process is still running
            print(f"Terminating process {proc.pid}...")
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                print(f"Process {proc.pid} did not terminate in time, killing...")
                proc.kill()

def main():
    """Main function to start the mock testing environment"""
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Start mock services
        unifi_proc = start_mock_unifi()
        gcash_proc = start_mock_gcash()
        
        # Wait for mock services to start
        print("Waiting for mock services to start...")
        time.sleep(2)
        
        # Register a mock client with the Unifi Controller
        register_mock_client()
        
        # Start main application
        app_proc = start_main_app()
        
        print("\nMock testing environment is ready!")
        print("----------------------------------")
        print("Mock Unifi Controller: http://localhost:8443")
        print("Mock GCash Payment: http://localhost:8000")
        print("Main Application: http://localhost:5000")
        print("\nTo simulate a captive portal redirect, run:")
        print("python simulate_portal_redirect.py")
        print("\nPress Ctrl+C to stop all services and exit.")
        
        # Wait for main app to exit
        app_proc.wait()
        
    except KeyboardInterrupt:
        print("\nShutting down mock environment...")
    finally:
        cleanup()

if __name__ == "__main__":
    main()