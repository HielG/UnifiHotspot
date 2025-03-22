import json
import os
import time
import uuid
import hmac
import hashlib
import requests
from datetime import datetime
from urllib.parse import urljoin

from flask import Flask, jsonify, request, render_template, redirect, url_for

app = Flask(__name__)
app.secret_key = "mock_gcash_secret_key"

# Mock database of payments
payments = {}

@app.route('/api/payments', methods=['POST'])
def create_payment():
    """Mock create payment endpoint"""
    data = request.json
    
    # Validate request
    if not data:
        return jsonify({
            'success': False,
            'error': 'Invalid request payload'
        }), 400
    
    # Check required fields
    required_fields = ['amount', 'reference_id', 'description']
    for field in required_fields:
        if field not in data:
            return jsonify({
                'success': False,
                'error': f'Missing required field: {field}'
            }), 400
    
    # Generate payment ID
    payment_id = str(uuid.uuid4())
    
    # Create payment object
    payment = {
        'id': payment_id,
        'reference_id': data['reference_id'],
        'amount': data['amount'],
        'description': data['description'],
        'customer_info': data.get('customer_info', {}),
        'status': 'PENDING',
        'created_at': int(time.time()),
        'updated_at': int(time.time()),
        'callback_url': data.get('callback_url', None)
    }
    
    # Store in database
    payments[payment_id] = payment
    
    # Generate checkout URL
    checkout_url = url_for('checkout_page', payment_id=payment_id, _external=True)
    
    return jsonify({
        'success': True,
        'payment_id': payment_id,
        'reference_id': data['reference_id'],
        'checkout_url': checkout_url,
        'status': 'PENDING'
    })

@app.route('/api/payments/<payment_id>', methods=['GET'])
def check_payment_status(payment_id):
    """Mock check payment status endpoint"""
    if payment_id not in payments:
        return jsonify({
            'success': False,
            'error': 'Payment not found'
        }), 404
    
    payment = payments[payment_id]
    
    return jsonify({
        'success': True,
        'payment_id': payment_id,
        'reference_id': payment['reference_id'],
        'status': payment['status'],
        'amount': payment['amount'],
        'created_at': payment['created_at'],
        'updated_at': payment['updated_at']
    })

@app.route('/checkout/<payment_id>', methods=['GET', 'POST'])
def checkout_page(payment_id):
    """Mock checkout page"""
    if payment_id not in payments:
        return "Payment not found", 404
    
    payment = payments[payment_id]
    
    if request.method == 'POST':
        # Process the payment
        action = request.form.get('action')
        
        if action == 'pay':
            # Update payment status to PAID
            payments[payment_id]['status'] = 'PAID'
            payments[payment_id]['updated_at'] = int(time.time())
            
            # Send webhook if callback URL is provided
            if payment['callback_url']:
                send_webhook(payment_id)
            
            return redirect(url_for('checkout_page', payment_id=payment_id, status='success'))
            
        elif action == 'cancel':
            # Update payment status to FAILED
            payments[payment_id]['status'] = 'FAILED'
            payments[payment_id]['updated_at'] = int(time.time())
            
            # Send webhook if callback URL is provided
            if payment['callback_url']:
                send_webhook(payment_id)
                
            return redirect(url_for('checkout_page', payment_id=payment_id, status='cancelled'))
    
    # Check if status is in query params
    status = request.args.get('status')
    
    # HTML for the checkout page
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Mock GCash Payment</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5; }}
            .container {{ max-width: 500px; margin: 0 auto; background-color: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
            .header {{ text-align: center; margin-bottom: 20px; }}
            .header img {{ width: 100px; height: auto; }}
            .payment-details {{ margin-bottom: 20px; }}
            .payment-details div {{ margin-bottom: 10px; }}
            .label {{ font-weight: bold; }}
            .amount {{ font-size: 24px; font-weight: bold; text-align: center; margin: 30px 0; }}
            .actions {{ display: flex; flex-direction: column; gap: 10px; }}
            .btn {{ padding: 12px; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; font-weight: bold; }}
            .btn-primary {{ background-color: #0074D9; color: white; }}
            .btn-secondary {{ background-color: #cccccc; color: #333; }}
            .status {{ text-align: center; margin: 20px 0; padding: 10px; border-radius: 5px; }}
            .status.success {{ background-color: #2ECC40; color: white; }}
            .status.failed {{ background-color: #FF4136; color: white; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Mock GCash Payment</h1>
            </div>
            
            {'<div class="status success">Payment successful!</div>' if status == 'success' else ''}
            {'<div class="status failed">Payment cancelled</div>' if status == 'cancelled' else ''}
            
            <div class="payment-details">
                <div><span class="label">Reference ID:</span> {payment['reference_id']}</div>
                <div><span class="label">Description:</span> {payment['description']}</div>
                <div class="amount">₱ {payment['amount']:.2f}</div>
            </div>
            
            {'' if status else f'''
            <form method="post">
                <div class="actions">
                    <button type="submit" name="action" value="pay" class="btn btn-primary">Pay Now</button>
                    <button type="submit" name="action" value="cancel" class="btn btn-secondary">Cancel</button>
                </div>
            </form>
            '''}
            
            <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #666;">
                This is a mock GCash payment page for testing purposes only.
            </div>
        </div>
    </body>
    </html>
    """
    
    return html

@app.route('/api/payments/<payment_id>/status', methods=['POST'])
def update_payment_status(payment_id):
    """Update payment status (used by checkout page)"""
    if payment_id not in payments:
        return jsonify({
            'success': False,
            'error': 'Payment not found'
        }), 404
    
    data = request.json
    if not data or 'status' not in data:
        return jsonify({
            'success': False,
            'error': 'Status not provided'
        }), 400
    
    status = data['status']
    if status not in ['PENDING', 'PAID', 'FAILED']:
        return jsonify({
            'success': False,
            'error': 'Invalid status'
        }), 400
    
    # Update payment status
    payments[payment_id]['status'] = status
    payments[payment_id]['updated_at'] = int(time.time())
    
    # Send webhook if callback URL is provided
    if payments[payment_id]['callback_url']:
        send_webhook(payment_id)
    
    return jsonify({
        'success': True,
        'payment_id': payment_id,
        'status': status
    })

def send_webhook(payment_id):
    """Send webhook notification to callback URL (simulated)"""
    payment = payments[payment_id]
    callback_url = payment['callback_url']
    
    # Create webhook payload
    payload = {
        'event_type': 'payment.successful' if payment['status'] == 'PAID' else 'payment.failed',
        'payment_id': payment_id,
        'reference_id': payment['reference_id'],
        'status': 'completed' if payment['status'] == 'PAID' else 'failed',
        'amount': payment['amount'],
        'created_at': payment['created_at'],
        'updated_at': payment['updated_at']
    }
    
    # Generate signature
    secret = "mock_webhook_secret"
    payload_str = json.dumps(payload)
    signature = hmac.new(
        secret.encode(),
        payload_str.encode(),
        hashlib.sha256
    ).hexdigest()
    
    # Send webhook (simulated)
    try:
        response = requests.post(
            callback_url,
            data=payload_str,
            headers={
                'Content-Type': 'application/json',
                'X-SIGNATURE': signature
            }
        )
        print(f"Webhook sent to {callback_url} - Status: {response.status_code}")
    except Exception as e:
        print(f"Failed to send webhook: {e}")

@app.route('/')
def index():
    """Mock index page"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Mock GCash Payment Gateway</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { font-family: Arial, sans-serif; margin: 0; padding: 20px; }
            .container { max-width: 800px; margin: 0 auto; }
            h1 { color: #0074D9; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            th { background-color: #f2f2f2; }
            tr:nth-child(even) { background-color: #f9f9f9; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Mock GCash Payment Gateway</h1>
            <p>This is a mock GCash payment gateway for testing purposes.</p>
            
            <h2>API Endpoints</h2>
            <ul>
                <li><code>POST /api/payments</code> - Create a new payment</li>
                <li><code>GET /api/payments/:payment_id</code> - Check payment status</li>
                <li><code>POST /api/payments/:payment_id/status</code> - Update payment status</li>
            </ul>
            
            <h2>Current Payments</h2>
            <table>
                <tr>
                    <th>ID</th>
                    <th>Reference ID</th>
                    <th>Amount</th>
                    <th>Status</th>
                    <th>Created At</th>
                </tr>
                """ + "".join([f"""
                <tr>
                    <td>{payment_id}</td>
                    <td>{payment['reference_id']}</td>
                    <td>₱ {payment['amount']:.2f}</td>
                    <td>{payment['status']}</td>
                    <td>{datetime.fromtimestamp(payment['created_at']).strftime('%Y-%m-%d %H:%M:%S')}</td>
                </tr>
                """ for payment_id, payment in payments.items()]) + """
            </table>
        </div>
    </body>
    </html>
    """

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)