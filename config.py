import os

# Database configuration
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///instance/wifi_hotspot.db")

# Flask application settings
SECRET_KEY = os.environ.get("SESSION_SECRET", "dev_secret_key_change_in_production")
DEBUG = os.environ.get("DEBUG", "True") == "True"

# Unifi Controller settings
UNIFI_CONTROLLER_URL = os.environ.get("UNIFI_CONTROLLER_URL")
UNIFI_USERNAME = os.environ.get("UNIFI_USERNAME")
UNIFI_PASSWORD = os.environ.get("UNIFI_PASSWORD")
UNIFI_SITE = os.environ.get("UNIFI_SITE", "default")
UNIFI_VERIFY_SSL = os.environ.get("UNIFI_VERIFY_SSL", "True") == "True"

# GCash API settings
GCASH_API_URL = os.environ.get("GCASH_API_URL")
GCASH_API_KEY = os.environ.get("GCASH_API_KEY")
GCASH_SECRET_KEY = os.environ.get("GCASH_SECRET_KEY")
GCASH_WEBHOOK_SECRET = os.environ.get("GCASH_WEBHOOK_SECRET")
GCASH_MERCHANT_ID = os.environ.get("GCASH_MERCHANT_ID")

# Application settings
APP_NAME = os.environ.get("APP_NAME", "WiFi Hotspot")
COMPANY_NAME = os.environ.get("COMPANY_NAME", "Example Company")
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "support@example.com")
CONTACT_PHONE = os.environ.get("CONTACT_PHONE", "+63 123 456 7890")
HOTSPOT_TERMS_URL = os.environ.get("HOTSPOT_TERMS_URL", "/terms")