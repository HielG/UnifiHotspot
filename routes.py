import os
import json
import uuid
import logging
from datetime import datetime, timedelta
from flask import (
    render_template, request, redirect, url_for, 
    jsonify, session, flash, abort
)
from app import app, db
from models import AirtimeOption, Transaction, Voucher
from unifi_controller import UnifiController
from payment_gateway import GCashPayment
from config import APP_NAME, COMPANY_NAME, CONTACT_EMAIL, CONTACT_PHONE, HOTSPOT_TERMS_URL

# Set up logging
logger = logging.getLogger(__name__)

# Initialize UnifiController and GCashPayment
unifi = UnifiController()
gcash = GCashPayment()

@app.route('/')
def index():
    """Landing page for the hotspot portal"""
    # Get client information from Unifi Controller redirect
    mac = request.args.get('id')
    ap = request.args.get('ap')
    client_ip = request.remote_addr
    
    # Check if we're in mock testing mode
    mock_testing = bool(os.environ.get('MOCK_TESTING') == 'True')
    
    if not mac:
        # Try to get MAC from session
        mac = session.get('client_mac')
        
        # If in mock testing mode and no MAC provided, use default test client
        if not mac and mock_testing:
            mac = app.config.get('DEFAULT_CLIENT_MAC')
            client_ip = app.config.get('DEFAULT_CLIENT_IP')
            ap = app.config.get('DEFAULT_AP_MAC')
            logger.info(f"Using test client: MAC={mac}, IP={client_ip}")
        elif not mac:
            # If no MAC address is provided and not in testing mode, show an error
            return render_template('index.html', 
                                 error="Unable to identify your device. Please reconnect to the WiFi network.",
                                 app_name=APP_NAME,
                                 company_name=COMPANY_NAME)
    
    # Store client information in session
    session['client_mac'] = mac
    session['client_ip'] = client_ip
    session['ap_mac'] = ap
    
    # In mock testing mode, skip client info check and go straight to airtime selection
    if mock_testing:
        logger.info(f"Mock testing mode: Redirecting client {mac} to airtime selection")
        return redirect(url_for('airtime_selection'))
    
    # For real environment, check if client already has an active session
    client_info = unifi.get_client_info(mac)
    if client_info and client_info.get('authorized', False):
        # Client is already authorized
        return render_template('index.html', 
                             client_info=client_info,
                             already_authorized=True,
                             app_name=APP_NAME,
                             company_name=COMPANY_NAME)
    
    # Redirect to airtime selection
    return redirect(url_for('airtime_selection'))

@app.route('/airtime')
def airtime_selection():
    """Airtime selection page"""
    # Get active airtime options
    options = AirtimeOption.query.filter_by(active=True).all()
    
    # Ensure client MAC is in session
    if 'client_mac' not in session:
        return redirect(url_for('index'))
    
    return render_template('airtime_selection.html', 
                         options=options,
                         app_name=APP_NAME,
                         company_name=COMPANY_NAME)

@app.route('/payment/<int:option_id>')
def payment(option_id):
    """Payment page for selected airtime option"""
    # Ensure client MAC is in session
    if 'client_mac' not in session:
        return redirect(url_for('index'))
    
    # Get selected airtime option
    option = AirtimeOption.query.get_or_404(option_id)
    
    # Generate reference ID for this transaction
    reference_id = gcash.generate_reference_id()
    
    # Create transaction record
    transaction = Transaction(
        reference_id=reference_id,
        mac_address=session.get('client_mac'),
        client_ip=session.get('client_ip'),
        airtime_option_id=option.id,
        amount=option.price,
        status='pending'
    )
    db.session.add(transaction)
    db.session.commit()
    
    # Store transaction ID in session
    session['transaction_id'] = transaction.id
    
    return render_template('payment.html', 
                         option=option,
                         transaction=transaction,
                         app_name=APP_NAME,
                         company_name=COMPANY_NAME)

@app.route('/api/create-payment', methods=['POST'])
def create_payment():
    """API endpoint to create a payment request"""
    # Ensure client MAC is in session
    if 'client_mac' not in session:
        return jsonify({'success': False, 'error': 'Session expired'}), 401
    
    data = request.json
    transaction_id = data.get('transaction_id')
    
    # Get transaction
    transaction = Transaction.query.get_or_404(transaction_id)
    
    # Verify transaction belongs to this client
    if transaction.mac_address != session.get('client_mac'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    # Create customer info object
    customer_info = {
        'id': transaction.mac_address.replace(':', ''),
        'name': f"WiFi User {transaction.mac_address[-6:]}",
        'email': '',
        'phone': ''
    }
    
    # Get airtime option
    option = AirtimeOption.query.get(transaction.airtime_option_id)
    
    # Create payment description
    description = f"WiFi Access: {option.name} ({option.duration} minutes) - {APP_NAME}"
    
    # Create payment request
    payment_result = gcash.create_payment(
        amount=transaction.amount,
        reference_id=transaction.reference_id,
        customer_info=customer_info,
        description=description
    )
    
    if payment_result['success']:
        # Update transaction with payment details
        transaction.payment_details = json.dumps({
            'payment_id': payment_result['payment_id'],
            'checkout_url': payment_result['checkout_url']
        })
        db.session.commit()
        
        return jsonify({
            'success': True,
            'checkout_url': payment_result['checkout_url'],
            'payment_id': payment_result['payment_id']
        })
    else:
        return jsonify({
            'success': False,
            'error': payment_result.get('error', 'Failed to create payment')
        }), 500

@app.route('/api/check-payment/<int:transaction_id>')
def check_payment(transaction_id):
    """API endpoint to check payment status"""
    # Ensure client MAC is in session
    if 'client_mac' not in session:
        return jsonify({'success': False, 'error': 'Session expired'}), 401
    
    # Get transaction
    transaction = Transaction.query.get_or_404(transaction_id)
    
    # Verify transaction belongs to this client
    if transaction.mac_address != session.get('client_mac'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    # Check if transaction is already completed
    if transaction.status == 'completed':
        return jsonify({
            'success': True,
            'status': 'completed',
            'redirect_url': url_for('success', transaction_id=transaction.id)
        })
    
    # Get payment details
    try:
        payment_details = json.loads(transaction.payment_details)
        payment_id = payment_details.get('payment_id')
    except (json.JSONDecodeError, TypeError, AttributeError):
        return jsonify({'success': False, 'error': 'Invalid payment details'}), 400
    
    # Check payment status
    payment_status = gcash.check_payment_status(payment_id)
    
    if payment_status['success']:
        if payment_status['status'] == 'PAID':
            # Payment successful, update transaction
            transaction.status = 'completed'
            transaction.updated_at = datetime.utcnow()
            
            # Get airtime option
            option = AirtimeOption.query.get(transaction.airtime_option_id)
            
            # Create voucher in Unifi Controller
            voucher_result = unifi.create_voucher(
                duration_minutes=option.duration,
                note=f"Payment: {transaction.reference_id} - MAC: {transaction.mac_address}"
            )
            
            if voucher_result:
                # Store voucher in database
                expires_at = datetime.utcnow() + timedelta(minutes=option.duration)
                voucher = Voucher(
                    transaction_id=transaction.id,
                    code=voucher_result['code'],
                    unifi_id=voucher_result['id'],
                    duration=option.duration,
                    expires_at=expires_at
                )
                db.session.add(voucher)
                
                # Apply voucher to client automatically
                auth_result = unifi.authorize_client(
                    mac=transaction.mac_address,
                    voucher_code=voucher_result['code']
                )
                
                if auth_result:
                    voucher.status = 'used'
                    voucher.used_by_mac = transaction.mac_address
                    voucher.used_at = datetime.utcnow()
                
                db.session.commit()
                
                return jsonify({
                    'success': True,
                    'status': 'completed',
                    'redirect_url': url_for('success', transaction_id=transaction.id)
                })
            else:
                transaction.status = 'error'
                db.session.commit()
                return jsonify({
                    'success': False,
                    'error': 'Failed to generate voucher',
                    'redirect_url': url_for('failure', transaction_id=transaction.id, error='voucher_failed')
                })
        else:
            # Payment still pending
            return jsonify({
                'success': True,
                'status': 'pending'
            })
    else:
        # Error checking payment
        return jsonify({
            'success': False,
            'error': payment_status.get('error', 'Failed to check payment status')
        }), 500

@app.route('/webhook/gcash', methods=['POST'])
def gcash_webhook():
    """Webhook endpoint for GCash payment notifications"""
    # Get signature from header
    signature = request.headers.get('X-SIGNATURE')
    if not signature:
        logger.error("Missing signature in webhook request")
        return jsonify({'status': 'error', 'message': 'Missing signature'}), 400
    
    # Get request payload
    payload = request.data.decode('utf-8')
    
    # Process webhook
    result = gcash.process_webhook(payload, signature)
    
    if not result['success']:
        logger.error(f"Failed to process webhook: {result.get('error')}")
        return jsonify({'status': 'error', 'message': result.get('error')}), 400
    
    # Handle successful payment
    if result.get('event_type') == 'payment.successful' and result.get('status') == 'completed':
        # Find transaction by reference ID
        transaction = Transaction.query.filter_by(reference_id=result.get('reference_id')).first()
        
        if not transaction:
            logger.error(f"Transaction not found for reference_id: {result.get('reference_id')}")
            return jsonify({'status': 'error', 'message': 'Transaction not found'}), 404
        
        # Update transaction status if not already completed
        if transaction.status != 'completed':
            transaction.status = 'completed'
            transaction.updated_at = datetime.utcnow()
            
            # Get airtime option
            option = AirtimeOption.query.get(transaction.airtime_option_id)
            
            # Create voucher in Unifi Controller
            voucher_result = unifi.create_voucher(
                duration_minutes=option.duration,
                note=f"Payment: {transaction.reference_id} - MAC: {transaction.mac_address}"
            )
            
            if voucher_result:
                # Store voucher in database
                expires_at = datetime.utcnow() + timedelta(minutes=option.duration)
                voucher = Voucher(
                    transaction_id=transaction.id,
                    code=voucher_result['code'],
                    unifi_id=voucher_result['id'],
                    duration=option.duration,
                    expires_at=expires_at
                )
                db.session.add(voucher)
                
                # Apply voucher to client automatically
                auth_result = unifi.authorize_client(
                    mac=transaction.mac_address,
                    voucher_code=voucher_result['code']
                )
                
                if auth_result:
                    voucher.status = 'used'
                    voucher.used_by_mac = transaction.mac_address
                    voucher.used_at = datetime.utcnow()
                
                db.session.commit()
                logger.info(f"Payment processed via webhook: {transaction.reference_id}")
            else:
                transaction.status = 'error'
                db.session.commit()
                logger.error(f"Failed to generate voucher for transaction: {transaction.reference_id}")
    
    # Handle failed payment
    elif result.get('event_type') == 'payment.failed' and result.get('status') == 'failed':
        # Find transaction by reference ID
        transaction = Transaction.query.filter_by(reference_id=result.get('reference_id')).first()
        
        if transaction:
            transaction.status = 'failed'
            transaction.updated_at = datetime.utcnow()
            transaction.payment_details = json.dumps({
                **json.loads(transaction.payment_details or '{}'),
                'error': result.get('error')
            })
            db.session.commit()
            logger.warning(f"Payment failed via webhook: {transaction.reference_id}")
    
    return jsonify({'status': 'success'})

@app.route('/success/<int:transaction_id>')
def success(transaction_id):
    """Success page after successful payment and voucher creation"""
    # Ensure client MAC is in session
    if 'client_mac' not in session:
        return redirect(url_for('index'))
    
    # Get transaction
    transaction = Transaction.query.get_or_404(transaction_id)
    
    # Verify transaction belongs to this client
    if transaction.mac_address != session.get('client_mac'):
        return abort(403)
    
    # Check if this is a mock payment that just completed
    mock_param = request.args.get('mock')
    payment_id = request.args.get('payment_id')
    
    if mock_param == 'true' and payment_id and transaction.status != 'completed':
        # Mark transaction as completed for mock testing
        transaction.status = 'completed'
        transaction.updated_at = datetime.utcnow()
        
        # Get airtime option
        option = AirtimeOption.query.get(transaction.airtime_option_id)
        
        # Create a mock voucher for testing
        import uuid
        mock_voucher_code = f"MOCK-{uuid.uuid4().hex[:8].upper()}"
        mock_voucher_id = f"mock-{uuid.uuid4().hex[:8]}"
        
        # Store voucher in database
        expires_at = datetime.utcnow() + timedelta(minutes=option.duration)
        voucher = Voucher(
            transaction_id=transaction.id,
            code=mock_voucher_code,
            unifi_id=mock_voucher_id,
            duration=option.duration,
            status='used',
            used_by_mac=transaction.mac_address,
            used_at=datetime.utcnow(),
            expires_at=expires_at
        )
        db.session.add(voucher)
        db.session.commit()
        logger.info(f"Created mock voucher for testing: {mock_voucher_code}")
    
    # Get voucher
    voucher = Voucher.query.filter_by(transaction_id=transaction.id).first()
    if not voucher:
        return redirect(url_for('failure', transaction_id=transaction.id, error='voucher_not_found'))
    
    # Get airtime option
    option = AirtimeOption.query.get(transaction.airtime_option_id)
    
    return render_template('success.html', 
                         transaction=transaction,
                         voucher=voucher,
                         option=option,
                         app_name=APP_NAME,
                         company_name=COMPANY_NAME)

@app.route('/failure/<int:transaction_id>')
def failure(transaction_id):
    """Failure page after failed payment or voucher creation"""
    # Get transaction
    transaction = Transaction.query.get_or_404(transaction_id)
    
    # Get error type
    error_type = request.args.get('error', 'unknown')
    
    # Get airtime option
    option = AirtimeOption.query.get(transaction.airtime_option_id)
    
    return render_template('failure.html', 
                         transaction=transaction,
                         option=option,
                         error_type=error_type,
                         app_name=APP_NAME,
                         company_name=COMPANY_NAME,
                         contact_email=CONTACT_EMAIL,
                         contact_phone=CONTACT_PHONE)

@app.route('/terms')
def terms():
    """Terms and conditions page"""
    return render_template('terms.html',
                         app_name=APP_NAME,
                         company_name=COMPANY_NAME)

@app.route('/mock/checkout/<payment_id>')
def mock_checkout(payment_id):
    """Mock checkout page for testing - automatically proceeds to payment success"""
    # Get reference ID from query parameters 
    reference_id = request.args.get('reference_id')
    amount = request.args.get('amount', 0)
    
    # Find the transaction 
    transaction = None
    try:
        # First try to look up by ID if reference_id is numeric
        if reference_id and reference_id.isdigit():
            transaction = Transaction.query.get(int(reference_id))
        
        # If not found, try to look up by reference_id
        if not transaction:
            transaction = Transaction.query.filter_by(reference_id=reference_id).first()
            
    except Exception as e:
        logger.error(f"Error looking up transaction: {str(e)}")
    
    if not transaction:
        return render_template('error.html', 
                             message="Transaction not found",
                             app_name=APP_NAME,
                             company_name=COMPANY_NAME)
    
    # Create HTML for mock checkout page with auto-redirect
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Mock GCash Payment</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css">
        <style>
            .container {{ max-width: 500px; margin: 40px auto; }}
            .payment-details {{ margin-bottom: 20px; }}
            .amount {{ font-size: 24px; font-weight: bold; text-align: center; margin: 30px 0; }}
            .status {{ text-align: center; margin: 20px 0; padding: 15px; border-radius: 5px; }}
            .status.processing {{ background-color: #2979ff; color: white; }}
            .header {{ text-align: center; margin-bottom: 30px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>Mock GCash Payment</h2>
            </div>
            
            <div class="status processing">
                <h4>Processing Payment...</h4>
                <p>Please wait while we complete your transaction.</p>
            </div>
            
            <div class="payment-details">
                <div class="amount">₱ {amount}</div>
                <div class="card p-3">
                    <p class="mb-1"><strong>Transaction ID:</strong> {transaction.id}</p>
                    <p class="mb-1"><strong>Reference:</strong> {transaction.reference_id}</p>
                    <p class="mb-0"><strong>Status:</strong> <span id="status-text">Processing</span></p>
                </div>
            </div>
            
            <div class="progress">
                <div class="progress-bar progress-bar-striped progress-bar-animated" style="width: 100%"></div>
            </div>
            
            <div class="text-center mt-4">
                <p class="text-muted">This is a mock payment page for testing purposes.</p>
            </div>
        </div>
        
        <script>
            // Automatically redirect to success page after 2 seconds
            setTimeout(function() {{
                document.getElementById('status-text').textContent = 'Completed';
                // Redirect to success page
                window.location.href = "/success/{transaction.id}?mock=true&payment_id={payment_id}";
            }}, 2000);
        </script>
    </body>
    </html>
    """
    
    return html
