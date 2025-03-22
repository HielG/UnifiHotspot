# WiFi Hotspot System with Unifi Controller Integration

This system provides a secure WiFi hotspot portal with Unifi Controller integration, custom airtime selection, GCash payment processing, and automatic voucher application.

## Features

- **Airtime Selection**: Users can choose from various airtime packages with different durations and prices.
- **GCash Payment Integration**: Secure payment processing via GCash.
- **Automatic Voucher Application**: Vouchers are automatically applied to the user's device after successful payment.
- **Admin Dashboard**: Admin panel for managing transactions and airtime options.
- **Responsive UI**: Mobile-friendly interface for a seamless user experience.

## Installation and Setup

### Prerequisites

- Python 3.11 or higher
- Flask and related packages (see requirements.txt)
- PostgreSQL database (optional, SQLite used by default)
- Unifi Controller access (for production use)

### Installation

1. Clone the repository:
   ```
   git clone https://github.com/yourusername/wifi-hotspot.git
   cd wifi-hotspot
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

3. Configure environment variables:
   ```
   export DATABASE_URL="sqlite:///wifi_hotspot.db"  # or use PostgreSQL
   export SESSION_SECRET="your_secure_session_key"
   
   # Unifi Controller settings
   export UNIFI_CONTROLLER_URL="https://your-unifi-controller:8443"
   export UNIFI_USERNAME="your_username"
   export UNIFI_PASSWORD="your_password"
   export UNIFI_SITE="default"
   export UNIFI_VERIFY_SSL="True"
   
   # GCash API settings
   export GCASH_API_URL="https://api.gcash.com"
   export GCASH_API_KEY="your_gcash_api_key"
   export GCASH_SECRET_KEY="your_gcash_secret_key"
   export GCASH_WEBHOOK_SECRET="your_gcash_webhook_secret"
   export GCASH_MERCHANT_ID="your_gcash_merchant_id"
   
   # Application settings
   export APP_NAME="WiFi Hotspot"
   export COMPANY_NAME="Your Company"
   export CONTACT_EMAIL="support@example.com"
   export CONTACT_PHONE="+63 123 456 7890"
   ```

4. Run the application:
   ```
   python main.py
   ```

### Local Testing with Mock Services

For development and testing without a real Unifi Controller or GCash payment gateway, you can use the provided mock services:

1. Start the mock testing environment:
   ```
   python start_mock_environment.py
   ```

   This script will start:
   - A mock Unifi Controller on port 8443
   - A mock GCash payment gateway on port 8000
   - The main application on port 5000

2. Simulate a captive portal redirect:
   ```
   python simulate_portal_redirect.py
   ```

   This will open your browser with a URL that simulates a redirect from the Unifi captive portal.

## Testing Workflow

1. Start the mock testing environment.
2. Run the portal redirect simulation to open the application.
3. Select an airtime package and proceed to payment.
4. Complete the payment in the mock GCash payment page.
5. Observe the voucher generation and automatic application.

## Admin Access

Access the admin dashboard at `/admin/login` with the default credentials:
- Username: `admin`
- Password: `admin123`

**Important:** Change the default admin password immediately after the first login.

## Production Deployment

For production deployment:

1. Use a production-ready WSGI server like Gunicorn:
   ```
   gunicorn --bind 0.0.0.0:5000 --workers 4 main:app
   ```

2. Set up a reverse proxy with Nginx or Apache.
3. Configure SSL for secure connections.
4. Use a PostgreSQL database for better performance and reliability.
5. Set proper environment variables for all configuration settings.

## License

This project is licensed under the MIT License - see the LICENSE file for details.