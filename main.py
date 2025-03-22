import os
from app import app

if __name__ == "__main__":
    # Check if we're in mock testing mode
    if os.environ.get('MOCK_TESTING') == 'True':
        print("Running in mock testing mode with mock services")
        # Use mock configuration
        import mock_config
        
        # Override app configuration with mock settings
        app.config['UNIFI_CONTROLLER_URL'] = mock_config.UNIFI_CONTROLLER_URL
        app.config['UNIFI_USERNAME'] = mock_config.UNIFI_USERNAME
        app.config['UNIFI_PASSWORD'] = mock_config.UNIFI_PASSWORD
        app.config['UNIFI_SITE'] = mock_config.UNIFI_SITE
        app.config['UNIFI_VERIFY_SSL'] = mock_config.UNIFI_VERIFY_SSL
        
        app.config['GCASH_API_URL'] = mock_config.GCASH_API_URL
        app.config['GCASH_API_KEY'] = mock_config.GCASH_API_KEY
        app.config['GCASH_SECRET_KEY'] = mock_config.GCASH_SECRET_KEY
        app.config['GCASH_WEBHOOK_SECRET'] = mock_config.GCASH_WEBHOOK_SECRET
        app.config['GCASH_MERCHANT_ID'] = mock_config.GCASH_MERCHANT_ID
        
        # Add test client MAC and IP to Flask app config
        app.config['DEFAULT_CLIENT_MAC'] = mock_config.DEFAULT_CLIENT_MAC
        app.config['DEFAULT_CLIENT_IP'] = mock_config.DEFAULT_CLIENT_IP
        app.config['DEFAULT_AP_MAC'] = mock_config.DEFAULT_AP_MAC
        
    app.run(host="0.0.0.0", port=5000, debug=True)
