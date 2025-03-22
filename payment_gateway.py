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
    
    def _generate_signature(self, data):
        """Generate HMAC signature for secure API calls"""
        msg = json.dumps(data).encode('utf-8')
        signature = hmac.new(
            self.secret_key.encode('utf-8'),
            msg=msg,
            digestmod=hashlib.sha256
        ).hexdigest()
        return signature
    
    def _verify_webhook_signature(self, payload, signature):
        """Verify the signature from GCash webhook"""
        calculated_signature = hmac.new(
            self.webhook_secret.encode('utf-8'),
            msg=payload.encode('utf-8'),
            digestmod=hashlib.sha256
        ).hexdigest()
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
