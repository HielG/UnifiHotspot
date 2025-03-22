# Mock configuration for testing without real Unifi Controller and GCash
import os

# Mock Unifi Controller configuration
UNIFI_CONTROLLER_URL = "http://localhost:8443"
UNIFI_USERNAME = "admin"
UNIFI_PASSWORD = "admin123"
UNIFI_SITE = "default"
UNIFI_VERIFY_SSL = False

# Mock GCash API configuration
GCASH_API_URL = "http://localhost:8000"
GCASH_API_KEY = "mock_api_key"
GCASH_SECRET_KEY = "mock_secret_key"
GCASH_WEBHOOK_SECRET = "mock_webhook_secret"
GCASH_MERCHANT_ID = "MOCK_MERCHANT"

# Default test client information
DEFAULT_CLIENT_MAC = "00:11:22:33:44:55"
DEFAULT_CLIENT_IP = "192.168.1.100"
DEFAULT_AP_MAC = "aa:bb:cc:dd:ee:ff"

# Application settings
APP_NAME = os.environ.get("APP_NAME", "WiFi Hotspot")
COMPANY_NAME = os.environ.get("COMPANY_NAME", "Example Company")
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "support@example.com")
CONTACT_PHONE = os.environ.get("CONTACT_PHONE", "+63 123 456 7890")

# Database configuration
# Use SQLite by default for testing
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///instance/wifi_hotspot.db")