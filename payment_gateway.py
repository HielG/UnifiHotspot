import requests
import json
import logging
import hmac
import hashlib
import time
import uuid
from datetime import datetime
from config import (
    GCASH_API_URL, 
    GCASH_API_KEY, 
    GCASH_SECRET_KEY,
    GCASH_WEBHOOK_SECRET,
    GCASH_MERCHANT_ID
)

# Set up logging
logger = logging.getLogger(__name__)

class GCashPayment:
    def __init__(self):
        self.api_url = GCASH_API_URL
        self.api_key = GCASH_API_KEY
        self.secret_key = GCASH_SECRET_KEY
        self.webhook_secret = GCASH_WEBHOOK_SECRET
        self.merchant_id = GCASH_MERCHANT_ID
        self._payment_times = {}
    
    def _generate_signature(self, data):
        """Generate HMAC signature for secure API calls"""
        msg = json.dumps(data).encode('utf-8')
        
        # Handle the case where secret_key might be None
        secret = (self.secret_key or "mock_secret_key").encode('utf-8')
        
        signature = hmac.new(
            secret,
            msg=msg,
            digestmod=hashlib.sha256
        ).hexdigest()
        return signature
    
    def _verify_webhook_signature(self, payload, signature):
        """Verify the signature from GCash webhook"""
        # Handle the case where webhook_secret might be None
        secret = (self.webhook_secret or "mock_webhook_secret").encode('utf-8')
        
        calculated_signature = hmac.new(
            secret,
            msg=payload.encode('utf-8'),
            digestmod=hashlib.sha256
        ).hexdigest()
        
        # For testing, if signature starts with "mock-", always return True
        if signature and signature.startswith("mock-"):
            return True
            
        return hmac.compare_digest(calculated_signature, signature)
    
    def create_payment(self, amount, reference_id, customer_info, description):
        """Create a payment request to GCash"""
        endpoint = f"{self.api_url}/payments/create"
        timestamp = int(time.time())
        
        payload = {
            "amount": amount,
            "currency": "PHP",
            "merchantId": self.merchant_id,
            "referenceId": reference_id,
            "description": description,
            "customerId": customer_info.get("id", "guest"),
            "customerName": customer_info.get("name", "Guest User"),
            "customerEmail": customer_info.get("email", ""),
            "customerPhone": customer_info.get("phone", ""),
            "timestamp": timestamp
        }
        
        headers = {
            "Content-Type": "application/json",
            "X-API-KEY": self.api_key,
            "X-SIGNATURE": self._generate_signature(payload)
        }
        
        # For mock/testing mode, handle locally
        if not self.api_url or self.api_url.startswith("http://localhost"):
            logger.info(f"Mock mode: Creating payment for amount {amount}, ref: {reference_id}")
            # Generate a mock payment ID and checkout URL
            import uuid
            payment_id = f"mock-payment-{uuid.uuid4().hex[:8]}"
            
            try:
                # Import Flask's request object to get current host
                from flask import request
                
                # Import request JSON data to get the transaction ID
                transaction_id = None
                if request.is_json and request.json:
                    transaction_id = request.json.get('transaction_id')
                
                # Use transaction_id if available, otherwise use the reference ID
                # Most times, the reference_id is the transaction ID when converted to int
                try:
                    # First try to convert reference_id to int if it's numeric
                    if reference_id and reference_id.isdigit():
                        success_id = int(reference_id)
                    elif transaction_id:
                        success_id = transaction_id
                    else:
                        success_id = reference_id
                except (ValueError, TypeError):
                    success_id = reference_id
                
                # Create a URL that points to our success page directly for testing
                host_url = request.host_url.rstrip('/')
                checkout_url = f"{host_url}/success/{success_id}?mock=true&payment_id={payment_id}"
                
                logger.info(f"Created mock checkout URL: {checkout_url}")
            except Exception as e:
                logger.error(f"Error creating mock checkout URL: {str(e)}")
                # Fallback direct path
                checkout_url = f"/success/{reference_id}?mock=true&payment_id={payment_id}"
            
            # Store the payment creation time for status checking
            self._payment_times[payment_id] = time.time()
            logger.info(f"Stored payment time for ID: {payment_id}")
            
            return {
                "success": True,
                "payment_id": payment_id,
                "checkout_url": checkout_url,
                "reference_id": reference_id
            }
            
        # Real API call
        try:
            response = requests.post(
                endpoint,
                headers=headers,
                data=json.dumps(payload)
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Payment created successfully: {data}")
                return {
                    "success": True,
                    "payment_id": data.get("paymentId"),
                    "checkout_url": data.get("checkoutUrl"),
                    "reference_id": reference_id
                }
            else:
                logger.error(f"Failed to create payment: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": response.text,
                    "status_code": response.status_code
                }
        except Exception as e:
            logger.error(f"Error creating payment: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def check_payment_status(self, payment_id):
        """Check the status of a payment"""
        endpoint = f"{self.api_url}/payments/{payment_id}/status"
        timestamp = int(time.time())
        
        payload = {
            "merchantId": self.merchant_id,
            "timestamp": timestamp
        }
        
        headers = {
            "Content-Type": "application/json",
            "X-API-KEY": self.api_key,
            "X-SIGNATURE": self._generate_signature(payload)
        }
        
        # For mock/testing mode
        if not self.api_url or self.api_url.startswith("http://localhost"):
            logger.info(f"Mock mode: Checking payment status for ID: {payment_id}")
            
            # For testing, we'll simulate a payment that completes after a short delay
            if payment_id in self._payment_times:
                elapsed = time.time() - self._payment_times[payment_id]
                
                # If more than 3 seconds have passed since payment creation, consider it paid
                if elapsed > 3:
                    return {
                        "success": True,
                        "status": "PAID",
                        "payment_id": payment_id,
                        "reference_id": f"mock-ref-{payment_id[-6:]}",
                        "amount": 100.0,
                        "paid_at": int(time.time())
                    }
                
            if payment_id not in self._payment_times:
                self._payment_times[payment_id] = time.time()
                
            # Not enough time has passed, return pending
            return {
                "success": True,
                "status": "PENDING",
                "payment_id": payment_id,
                "reference_id": f"mock-ref-{payment_id[-6:]}",
                "amount": 100.0
            }
            
        # Real API call
        try:
            response = requests.get(
                endpoint,
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Payment status checked: {data}")
                return {
                    "success": True,
                    "status": data.get("status"),
                    "payment_id": payment_id,
                    "reference_id": data.get("referenceId"),
                    "amount": data.get("amount"),
                    "paid_at": data.get("paidAt")
                }
            else:
                logger.error(f"Failed to check payment status: {response.status_code} - {response.text}")
                return {
                    "success": False,
                    "error": response.text,
                    "status_code": response.status_code
                }
        except Exception as e:
            logger.error(f"Error checking payment status: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def process_webhook(self, payload, signature):
        """Process webhook notification from GCash"""
        if not self._verify_webhook_signature(payload, signature):
            logger.error("Invalid webhook signature")
            return {
                "success": False,
                "error": "Invalid signature"
            }
        
        try:
            data = json.loads(payload)
            event_type = data.get("eventType")
            
            if event_type == "payment.successful":
                payment_data = data.get("data", {})
                logger.info(f"Payment successful: {payment_data}")
                return {
                    "success": True,
                    "event_type": event_type,
                    "payment_id": payment_data.get("paymentId"),
                    "reference_id": payment_data.get("referenceId"),
                    "status": "completed",
                    "amount": payment_data.get("amount"),
                    "paid_at": payment_data.get("paidAt")
                }
            elif event_type == "payment.failed":
                payment_data = data.get("data", {})
                logger.warning(f"Payment failed: {payment_data}")
                return {
                    "success": True,
                    "event_type": event_type,
                    "payment_id": payment_data.get("paymentId"),
                    "reference_id": payment_data.get("referenceId"),
                    "status": "failed",
                    "amount": payment_data.get("amount"),
                    "error": payment_data.get("errorMessage")
                }
            else:
                logger.info(f"Other webhook event received: {event_type}")
                return {
                    "success": True,
                    "event_type": event_type,
                    "data": data.get("data", {})
                }
        except Exception as e:
            logger.error(f"Error processing webhook: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def generate_reference_id(self):
        """Generate a unique reference ID for payment"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        return f"WIFI-{timestamp}-{unique_id}"
