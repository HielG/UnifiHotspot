import os

# Unifi Controller settings
UNIFI_CONTROLLER_URL = os.environ.get('UNIFI_CONTROLLER_URL', 'https://unifi-controller.local:8443')
UNIFI_USERNAME = os.environ.get('UNIFI_USERNAME', 'admin')
UNIFI_PASSWORD = os.environ.get('UNIFI_PASSWORD', 'password')
UNIFI_SITE = os.environ.get('UNIFI_SITE', 'default')
UNIFI_VERIFY_SSL = os.environ.get('UNIFI_VERIFY_SSL', 'False').lower() == 'true'

# GCash payment settings
GCASH_API_URL = os.environ.get('GCASH_API_URL', 'https://api.gcash.com')
GCASH_API_KEY = os.environ.get('GCASH_API_KEY', 'your-gcash-api-key')
GCASH_SECRET_KEY = os.environ.get('GCASH_SECRET_KEY', 'your-gcash-secret-key')
GCASH_WEBHOOK_SECRET = os.environ.get('GCASH_WEBHOOK_SECRET', 'your-gcash-webhook-secret')
GCASH_MERCHANT_ID = os.environ.get('GCASH_MERCHANT_ID', 'your-gcash-merchant-id')

# Application settings
APP_NAME = os.environ.get('APP_NAME', 'WiFi Hotspot')
COMPANY_NAME = os.environ.get('COMPANY_NAME', 'Your Company')
CONTACT_EMAIL = os.environ.get('CONTACT_EMAIL', 'support@example.com')
CONTACT_PHONE = os.environ.get('CONTACT_PHONE', '+63 123 456 7890')
HOTSPOT_TERMS_URL = os.environ.get('HOTSPOT_TERMS_URL', '/terms')

# Security settings
SESSION_TIMEOUT = int(os.environ.get('SESSION_TIMEOUT', '30'))  # minutes
