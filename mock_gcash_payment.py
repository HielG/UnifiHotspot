import json
import uuid
import logging
import time
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string, redirect

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Mock GCash Payment API
mock_gcash_app = Flask(__name__)
mock_gcash_app.secret_key = "mock_gcash_secret_key"

# In-memory storage for mock data
payments = {}  # payment_id -> payment info

# Mock API credentials
MOCK_API_KEY = "mock_api_key"
MOCK_SECRET_KEY = "mock_secret_key"
MOCK_WEBHOOK_SECRET = "mock_webhook_secret"
MOCK_MERCHANT_ID = "mock_merchant_id"

@mock_gcash_app.route('/payments/create', methods=['POST'])
def create_payment():
    """Mock create payment endpoint"""
    # Verify API key
    api_key = request.headers.get('X-API-KEY')
    if api_key != MOCK_API_KEY:
        return jsonify({'error': 'Invalid API key'}), 401
    
    # Get request data
    data = request.json
    
    # Validate required fields
    required_fields = ['amount', 'currency', 'merchantId', 'referenceId', 'description']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    # Generate payment ID
    payment_id = f"PAYMENT-{uuid.uuid4().hex}"
    
    # Create payment record
    payment = {
        'paymentId': payment_id,
        'referenceId': data['referenceId'],
        'amount': data['amount'],
        'currency': data['currency'],
        'description': data['description'],
        'status': 'PENDING',
        'createdAt': int(time.time()),
        'customerId': data.get('customerId', ''),
        'customerName': data.get('customerName', ''),
        'customerEmail': data.get('customerEmail', ''),
        'customerPhone': data.get('customerPhone', '')
    }
    
    # Store payment in in-memory database
    payments[payment_id] = payment
    
    # Generate checkout URL
    checkout_url = f"/checkout/{payment_id}"
    
    # Return response
    return jsonify({
        'paymentId': payment_id,
        'referenceId': data['referenceId'],
        'checkoutUrl': checkout_url,
        'status': 'PENDING',
        'createdAt': payment['createdAt']
    })

@mock_gcash_app.route('/payments/<payment_id>/status', methods=['GET'])
def check_payment_status(payment_id):
    """Mock check payment status endpoint"""
    # Verify API key
    api_key = request.headers.get('X-API-KEY')
    if api_key != MOCK_API_KEY:
        return jsonify({'error': 'Invalid API key'}), 401
    
    # Check if payment exists
    if payment_id not in payments:
        return jsonify({'error': 'Payment not found'}), 404
    
    payment = payments[payment_id]
    
    # Return payment status
    return jsonify({
        'paymentId': payment_id,
        'referenceId': payment['referenceId'],
        'amount': payment['amount'],
        'currency': payment['currency'],
        'status': payment['status'],
        'createdAt': payment['createdAt'],
        'paidAt': payment.get('paidAt')
    })

@mock_gcash_app.route('/checkout/<payment_id>', methods=['GET'])
def checkout_page(payment_id):
    """Mock checkout page"""
    # Check if payment exists
    if payment_id not in payments:
        return "Payment not found", 404
    
    payment = payments[payment_id]
    
    # Generate HTML for checkout page
    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Mock GCash Checkout</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 20px;
                background-color: #f5f5f5;
            }
            .container {
                max-width: 500px;
                margin: 0 auto;
                background: white;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
                padding: 20px;
            }
            .header {
                text-align: center;
                margin-bottom: 20px;
            }
            .header img {
                height: 60px;
            }
            .payment-details {
                margin-bottom: 20px;
                padding: 15px;
                background: #f9f9f9;
                border-radius: 5px;
            }
            .payment-details div {
                margin-bottom: 10px;
            }
            .label {
                font-weight: bold;
                color: #666;
            }
            .value {
                float: right;
            }
            .amount {
                font-size: 24px;
                font-weight: bold;
                color: #0066cc;
            }
            .buttons {
                display: flex;
                flex-direction: column;
                gap: 10px;
            }
            button {
                padding: 12px;
                border: none;
                border-radius: 5px;
                font-weight: bold;
                cursor: pointer;
            }
            .pay-button {
                background-color: #00a1e0;
                color: white;
            }
            .cancel-button {
                background-color: #f1f1f1;
                color: #333;
            }
            .loading {
                display: none;
                text-align: center;
                padding: 20px;
            }
            .spinner {
                border: 4px solid #f3f3f3;
                border-top: 4px solid #0066cc;
                border-radius: 50%;
                width: 30px;
                height: 30px;
                animation: spin 1s linear infinite;
                margin: 0 auto 15px;
            }
            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>GCash Payment</h2>
                <p>Complete your payment securely</p>
            </div>
            
            <div class="payment-details">
                <div>
                    <span class="label">Merchant:</span>
                    <span class="value">{{ payment.merchantId }}</span>
                </div>
                <div>
                    <span class="label">Description:</span>
                    <span class="value">{{ payment.description }}</span>
                </div>
                <div>
                    <span class="label">Reference:</span>
                    <span class="value">{{ payment.referenceId }}</span>
                </div>
                <div>
                    <span class="label">Amount:</span>
                    <span class="value amount">₱{{ "%.2f"|format(payment.amount) }}</span>
                </div>
            </div>
            
            <div id="payment-form">
                <div class="buttons">
                    <button class="pay-button" onclick="processPayment('PAID')">Pay Now</button>
                    <button class="cancel-button" onclick="processPayment('FAILED')">Cancel Payment</button>
                </div>
            </div>
            
            <div id="loading" class="loading">
                <div class="spinner"></div>
                <p id="loading-message">Processing your payment...</p>
            </div>
        </div>
        
        <script>
            function processPayment(status) {
                // Show loading
                document.getElementById('payment-form').style.display = 'none';
                document.getElementById('loading').style.display = 'block';
                
                // Simulate payment processing
                setTimeout(() => {
                    // Make API call to update payment status
                    fetch('/update-payment-status/{{ payment_id }}', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify({ status: status })
                    })
                    .then(response => response.json())
                    .then(data => {
                        if (data.success) {
                            // Update loading message
                            document.getElementById('loading-message').textContent = 
                                status === 'PAID' ? 'Payment successful! Redirecting...' : 'Payment cancelled. Redirecting...';
                            
                            // Send webhook
                            return fetch('/send-webhook/{{ payment_id }}', {
                                method: 'POST',
                                headers: {
                                    'Content-Type': 'application/json'
                                },
                                body: JSON.stringify({ status: status })
                            });
                        } else {
                            throw new Error(data.error || 'Failed to update payment');
                        }
                    })
                    .then(response => response.json())
                    .then(data => {
                        // Redirect after a delay
                        setTimeout(() => {
                            window.location.href = data.redirectUrl || '/';
                        }, 2000);
                    })
                    .catch(error => {
                        console.error('Error:', error);
                        document.getElementById('loading-message').textContent = 'An error occurred. Please try again.';
                        setTimeout(() => {
                            document.getElementById('payment-form').style.display = 'block';
                            document.getElementById('loading').style.display = 'none';
                        }, 2000);
                    });
                }, 1500);
            }
        </script>
    </body>
    </html>
    """, payment=payment, payment_id=payment_id)

@mock_gcash_app.route('/update-payment-status/<payment_id>', methods=['POST'])
def update_payment_status(payment_id):
    """Update payment status (used by checkout page)"""
    # Check if payment exists
    if payment_id not in payments:
        return jsonify({'success': False, 'error': 'Payment not found'}), 404
    
    data = request.json
    status = data.get('status')
    
    if status not in ['PAID', 'FAILED', 'PENDING']:
        return jsonify({'success': False, 'error': 'Invalid status'}), 400
    
    # Update payment status
    payments[payment_id]['status'] = status
    
    # Add additional fields based on status
    if status == 'PAID':
        payments[payment_id]['paidAt'] = int(time.time())
    
    return jsonify({'success': True})

@mock_gcash_app.route('/send-webhook/<payment_id>', methods=['POST'])
def send_webhook(payment_id):
    """Send webhook notification to callback URL (simulated)"""
    # Check if payment exists
    if payment_id not in payments:
        return jsonify({'success': False, 'error': 'Payment not found'}), 404
    
    data = request.json
    status = data.get('status')
    payment = payments[payment_id]
    
    # In a real implementation, this would make an HTTP request to a webhook URL
    # For this mock, we'll just log the webhook and include a redirect URL
    
    logger.info(f"Webhook notification for payment {payment_id}: {status}")
    
    # Generate callback URL for the main application
    callback_url = 'http://localhost:5000'
    
    # Build different redirect URLs based on status
    if status == 'PAID':
        redirect_url = f"{callback_url}/success/{payment_id}"
        event_type = "payment.successful"
    else:
        redirect_url = f"{callback_url}/failure/{payment_id}"
        event_type = "payment.failed"
    
    return jsonify({
        'success': True,
        'redirectUrl': redirect_url,
        'eventType': event_type
    })

@mock_gcash_app.route('/')
def index():
    """Mock index page"""
    return """
    <html>
        <head><title>Mock GCash Payment Gateway</title></head>
        <body>
            <h1>Mock GCash Payment Gateway</h1>
            <p>This is a mock GCash Payment API for testing purposes.</p>
            <h2>Recent Payments</h2>
            <pre id="payments"></pre>
            
            <script>
                // Display payments
                const paymentsDiv = document.getElementById('payments');
                const payments = %s;
                paymentsDiv.textContent = JSON.stringify(payments, null, 2);
            </script>
        </body>
    </html>
    """ % json.dumps(payments)

if __name__ == '__main__':
    mock_gcash_app.run(host='0.0.0.0', port=8000, debug=True)