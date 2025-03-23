import os
import json
import requests
import logging

# Set up logging
logger = logging.getLogger(__name__)

def register_mock_client(mac, ip, ap):
    """Register a client with the mock Unifi Controller"""
    mock_unifi_url = "http://localhost:8443/register_client"
    
    try:
        # Prepare data
        client_data = {
            'mac': mac,
            'ip': ip,
            'ap': ap
        }
        
        # Make request
        response = requests.post(
            mock_unifi_url, 
            json=client_data, 
            timeout=5
        )
        
        if response.status_code == 200:
            logger.info(f"Successfully registered mock client: {mac}")
            return True
        else:
            logger.error(f"Failed to register mock client: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        logger.error(f"Error registering mock client: {str(e)}")
        return False

class MockUnifiController:
    """Mock implementation of UnifiController class for testing"""
    def __init__(self):
        self.base_url = "http://localhost:8443"
        self.logged_in = True
        self.username = "mock_admin"
        self.password = "mock_password"
        self.site = "default"
        self.verify_ssl = False
        self.cookies = None
        self.session = None
    
    def login(self):
        """Mock login method"""
        logger.info("Mock Unifi Controller login (simulated)")
        self.logged_in = True
        return True
    
    def create_voucher(self, duration_minutes, note="Created via WiFi Hotspot Portal"):
        """Create a mock voucher that's compatible with the real implementation"""
        logger.info(f"Creating mock voucher with duration: {duration_minutes} minutes")
        
        # Generate a mock voucher code
        import uuid
        import time
        from datetime import datetime, timedelta
        
        voucher_code = f"MOCK-{uuid.uuid4().hex[:6].upper()}"
        create_time = int(time.time())
        end_time = create_time + (duration_minutes * 60)
        
        # Create a format identical to what the real controller would return
        return {
            'id': str(uuid.uuid4()),
            'code': voucher_code,
            'duration': duration_minutes,
            'quota': 1,
            'create_time': create_time,
            'expire_time': end_time
        }
    
    def get_voucher_code(self, create_time):
        """Get voucher code by creation timestamp - simulated for mock"""
        import uuid
        
        # Just return a mock voucher with this creation time
        voucher_code = f"MOCK-{uuid.uuid4().hex[:6].upper()}"
        
        return {
            'id': str(uuid.uuid4()),
            'code': voucher_code,
            'duration': 60,  # Default to 60 minutes
            'quota': 1,
            'create_time': create_time,
            'expire_time': create_time + (60 * 60)
        }
    
    def authorize_client(self, mac, voucher_code):
        """Mock authorize client"""
        logger.info(f"Authorizing mock client {mac} with voucher {voucher_code}")
        return True
    
    def get_client_info(self, mac):
        """Mock get client info"""
        logger.info(f"Getting info for mock client {mac}")
        
        # Return mock client info
        return {
            'ip': '192.168.1.100',
            'hostname': f'MockDevice-{mac[-6:]}',
            'first_seen': 1615200000,
            'last_seen': 1615300000,
            'is_guest': True,
            'authorized': False
        }

class MockGCashPayment:
    """Mock implementation of GCashPayment class for testing"""
    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.api_key = "mock_api_key"
        self.secret_key = "mock_secret_key"
        self.webhook_secret = "mock_webhook_secret"
        self.merchant_id = "MOCK_MERCHANT"
        self._mock_payments = {}
    
    def _generate_signature(self, data):
        """Generate mock signature"""
        return "mock-signature-" + str(hash(str(data)) % 10000)
    
    def _verify_webhook_signature(self, payload, signature):
        """Verify mock signature"""
        return True
    
    def create_payment(self, amount, reference_id, customer_info, description):
        """Create a mock payment request"""
        logger.info(f"Creating mock payment for amount: {amount}, ref: {reference_id}")
        
        # Generate payment ID
        import uuid
        payment_id = f"mock-payment-{uuid.uuid4().hex[:8]}"
        
        # Generate checkout URL
        checkout_url = f"http://localhost:8000/checkout/{payment_id}"
        
        return {
            'success': True,
            'payment_id': payment_id,
            'checkout_url': checkout_url
        }
    
    def check_payment_status(self, payment_id):
        """Check mock payment status"""
        logger.info(f"Checking mock payment status for: {payment_id}")
        
        # For mock environment, always return success for testing
        import time
        import random
        
        # Simulate a payment that completes after a few seconds
        if not hasattr(self, '_payment_times'):
            self._payment_times = {}
            
        if payment_id not in self._payment_times:
            self._payment_times[payment_id] = time.time()
            
        # If payment was created more than 3 seconds ago, return PAID
        if time.time() - self._payment_times[payment_id] > 3:
            return {
                'success': True,
                'status': 'PAID',
                'payment_id': payment_id
            }
        else:
            return {
                'success': True,
                'status': 'PENDING',
                'payment_id': payment_id
            }
    
    def process_webhook(self, payload, signature):
        """Process mock webhook"""
        logger.info("Processing mock webhook notification")
        
        # Parse payload
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            return {'success': False, 'error': 'Invalid JSON payload'}
        
        # Extract data
        event_type = data.get('event_type', 'payment.successful')
        payment_id = data.get('payment_id', 'mock-payment-id')
        status = data.get('status', 'completed')
        reference_id = data.get('reference_id', 'mock-reference-id')
        
        return {
            'success': True,
            'event_type': event_type,
            'payment_id': payment_id,
            'status': status,
            'reference_id': reference_id
        }
    
    def generate_reference_id(self):
        """Generate a unique reference ID for payment"""
        import uuid
        return f"mock-ref-{uuid.uuid4().hex[:10]}"

# Function to replace real services with mock ones
def use_mock_services():
    """Replace real service implementations with mock ones for testing"""
    import sys
    
    # Replace the UnifiController class at runtime
    import unifi_controller
    original_unifi = unifi_controller.UnifiController
    unifi_controller.UnifiController = MockUnifiController
    
    # Replace the GCashPayment class at runtime
    import payment_gateway
    original_gcash = payment_gateway.GCashPayment
    payment_gateway.GCashPayment = MockGCashPayment
    
    logger.info("Using mock services for testing")