import requests
import json
import logging
import urllib3
from datetime import datetime, timedelta
from config import (
    UNIFI_CONTROLLER_URL, 
    UNIFI_USERNAME, 
    UNIFI_PASSWORD, 
    UNIFI_SITE,
    UNIFI_VERIFY_SSL
)

# Set up logging
logger = logging.getLogger(__name__)

# Disable SSL warnings if verification is disabled
if not UNIFI_VERIFY_SSL:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class UnifiController:
    def __init__(self):
        # Ensure base_url is never None to prevent URL errors
        self.base_url = UNIFI_CONTROLLER_URL or "http://localhost:8443"
        self.username = UNIFI_USERNAME
        self.password = UNIFI_PASSWORD
        self.site = UNIFI_SITE
        self.verify_ssl = UNIFI_VERIFY_SSL
        self.cookies = None
        self.session = requests.Session()
        self.logged_in = False
    
    def _check_response(self, response):
        """Check response status and handle errors"""
        if response.status_code == 401:
            logger.warning("Unauthorized access to Unifi Controller, trying to login again")
            self.login()
            return False
        elif response.status_code != 200:
            logger.error(f"Error response from Unifi Controller: {response.status_code} - {response.text}")
            return False
        return True
    
    def login(self):
        """Log in to the Unifi Controller"""
        login_url = f"{self.base_url}/api/login"
        headers = {'Content-Type': 'application/json'}
        payload = {
            'username': self.username,
            'password': self.password,
            'remember': True
        }
        
        try:
            response = self.session.post(
                login_url, 
                headers=headers, 
                data=json.dumps(payload), 
                verify=self.verify_ssl
            )
            
            if response.status_code == 200:
                self.cookies = response.cookies
                self.logged_in = True
                logger.info("Successfully logged in to Unifi Controller")
                return True
            else:
                logger.error(f"Failed to login to Unifi Controller: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"Error connecting to Unifi Controller: {str(e)}")
            return False
    
    def create_voucher(self, duration_minutes, note="Created via WiFi Hotspot Portal"):
        """Create a voucher with specified duration"""
        if not self.logged_in:
            if not self.login():
                return None
        
        create_url = f"{self.base_url}/api/s/{self.site}/cmd/hotspot"
        headers = {'Content-Type': 'application/json'}
        payload = {
            "cmd": "create-voucher",
            "expire": duration_minutes,
            "n": 1,  # Number of vouchers to create
            "quota": 1,  # Number of times the voucher can be used
            "note": note
        }
        
        try:
            response = self.session.post(
                create_url, 
                headers=headers, 
                data=json.dumps(payload), 
                cookies=self.cookies, 
                verify=self.verify_ssl
            )
            
            if not self._check_response(response):
                return self.create_voucher(duration_minutes, note)
            
            data = response.json()
            if data.get('meta', {}).get('rc') == 'ok':
                create_time = data.get('data')[0].get('create_time')
                return self.get_voucher_code(create_time)
            else:
                logger.error(f"Failed to create voucher: {data}")
                return None
        except Exception as e:
            logger.error(f"Error creating voucher: {str(e)}")
            return None
    
    def get_voucher_code(self, create_time):
        """Get voucher code by creation timestamp"""
        if not self.logged_in:
            if not self.login():
                return None
        
        vouchers_url = f"{self.base_url}/api/s/{self.site}/stat/voucher"
        
        try:
            response = self.session.get(
                vouchers_url, 
                cookies=self.cookies, 
                verify=self.verify_ssl
            )
            
            if not self._check_response(response):
                return self.get_voucher_code(create_time)
            
            data = response.json()
            if data.get('meta', {}).get('rc') == 'ok':
                vouchers = data.get('data', [])
                for voucher in vouchers:
                    if voucher.get('create_time') == create_time:
                        voucher_details = {
                            'id': voucher.get('_id'),
                            'code': voucher.get('code'),
                            'duration': voucher.get('duration'),
                            'quota': voucher.get('quota'),
                            'create_time': voucher.get('create_time'),
                            'expire_time': voucher.get('end_time')
                        }
                        return voucher_details
                logger.error(f"Voucher with create_time {create_time} not found")
                return None
            else:
                logger.error(f"Failed to get vouchers: {data}")
                return None
        except Exception as e:
            logger.error(f"Error getting voucher code: {str(e)}")
            return None
    
    def authorize_client(self, mac, voucher_code):
        """Authorize a client using a voucher code"""
        if not self.logged_in:
            if not self.login():
                return False
        
        authorize_url = f"{self.base_url}/api/s/{self.site}/cmd/stamgr"
        headers = {'Content-Type': 'application/json'}
        payload = {
            "cmd": "authorize-guest",
            "mac": mac,
            "minutes": 1,  # This will be overridden by the voucher
            "voucher": voucher_code
        }
        
        try:
            response = self.session.post(
                authorize_url, 
                headers=headers, 
                data=json.dumps(payload), 
                cookies=self.cookies, 
                verify=self.verify_ssl
            )
            
            if not self._check_response(response):
                return self.authorize_client(mac, voucher_code)
            
            data = response.json()
            if data.get('meta', {}).get('rc') == 'ok':
                logger.info(f"Successfully authorized client {mac} with voucher {voucher_code}")
                return True
            else:
                logger.error(f"Failed to authorize client: {data}")
                return False
        except Exception as e:
            logger.error(f"Error authorizing client: {str(e)}")
            return False
    
    def get_client_info(self, mac):
        """Get information about a client by MAC address"""
        if not self.logged_in:
            if not self.login():
                return None
        
        client_url = f"{self.base_url}/api/s/{self.site}/stat/sta"
        
        try:
            response = self.session.get(
                client_url, 
                cookies=self.cookies, 
                verify=self.verify_ssl
            )
            
            if not self._check_response(response):
                return self.get_client_info(mac)
            
            data = response.json()
            if data.get('meta', {}).get('rc') == 'ok':
                clients = data.get('data', [])
                for client in clients:
                    if client.get('mac') == mac:
                        client_details = {
                            'ip': client.get('ip'),
                            'hostname': client.get('hostname'),
                            'first_seen': client.get('first_seen'),
                            'last_seen': client.get('last_seen'),
                            'is_guest': client.get('is_guest'),
                            'authorized': client.get('authorized')
                        }
                        return client_details
                logger.warning(f"Client with MAC {mac} not found")
                return None
            else:
                logger.error(f"Failed to get client info: {data}")
                return None
        except Exception as e:
            logger.error(f"Error getting client info: {str(e)}")
            return None
