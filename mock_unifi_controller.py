import json
import uuid
import logging
import time
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, session

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Mock Unifi Controller API
mock_unifi_app = Flask(__name__)
mock_unifi_app.secret_key = "mock_unifi_secret_key"

# In-memory storage for mock data
clients = {}  # MAC address -> client info
vouchers = {}  # Voucher code -> voucher info

# Login credentials
MOCK_USERNAME = "admin"
MOCK_PASSWORD = "password"

@mock_unifi_app.route('/api/login', methods=['POST'])
def login():
    """Mock login endpoint"""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if username == MOCK_USERNAME and password == MOCK_PASSWORD:
        # Set a mock session cookie
        session['authenticated'] = True
        return jsonify({'meta': {'rc': 'ok'}}), 200
    else:
        return jsonify({'meta': {'rc': 'error', 'msg': 'Invalid credentials'}}), 401

@mock_unifi_app.route('/api/s/<site>/cmd/hotspot', methods=['POST'])
def create_voucher(site):
    """Mock create voucher endpoint"""
    if not session.get('authenticated'):
        return jsonify({'meta': {'rc': 'error', 'msg': 'Unauthorized'}}), 401
    
    data = request.json
    if data.get('cmd') != 'create-voucher':
        return jsonify({'meta': {'rc': 'error', 'msg': 'Invalid command'}}), 400
    
    duration = data.get('expire', 60)  # Default 60 minutes
    note = data.get('note', 'Created via mock controller')
    
    # Generate a random voucher code
    code = f"WIFI-{uuid.uuid4().hex[:8].upper()}"
    create_time = int(time.time())
    
    # Store voucher in in-memory database
    voucher_id = str(uuid.uuid4())
    vouchers[code] = {
        '_id': voucher_id,
        'code': code,
        'duration': duration,
        'quota': data.get('quota', 1),
        'create_time': create_time,
        'end_time': create_time + (duration * 60),
        'note': note,
        'status': 'unused'
    }
    
    # Return response in Unifi format
    return jsonify({
        'meta': {'rc': 'ok'},
        'data': [{
            '_id': voucher_id,
            'create_time': create_time
        }]
    })

@mock_unifi_app.route('/api/s/<site>/stat/voucher', methods=['GET'])
def get_vouchers(site):
    """Mock get vouchers endpoint"""
    if not session.get('authenticated'):
        return jsonify({'meta': {'rc': 'error', 'msg': 'Unauthorized'}}), 401
    
    # Return all vouchers in Unifi format
    return jsonify({
        'meta': {'rc': 'ok'},
        'data': list(vouchers.values())
    })

@mock_unifi_app.route('/api/s/<site>/cmd/stamgr', methods=['POST'])
def authorize_client(site):
    """Mock authorize client endpoint"""
    if not session.get('authenticated'):
        return jsonify({'meta': {'rc': 'error', 'msg': 'Unauthorized'}}), 401
    
    data = request.json
    if data.get('cmd') != 'authorize-guest':
        return jsonify({'meta': {'rc': 'error', 'msg': 'Invalid command'}}), 400
    
    mac = data.get('mac')
    voucher_code = data.get('voucher')
    
    if not mac or not voucher_code:
        return jsonify({'meta': {'rc': 'error', 'msg': 'Missing MAC or voucher code'}}), 400
    
    # Check if voucher exists and is valid
    if voucher_code not in vouchers:
        return jsonify({'meta': {'rc': 'error', 'msg': 'Invalid voucher code'}}), 400
    
    voucher = vouchers[voucher_code]
    if voucher['status'] == 'used' and voucher['quota'] <= 0:
        return jsonify({'meta': {'rc': 'error', 'msg': 'Voucher already used'}}), 400
    
    # Update voucher status
    voucher['status'] = 'used'
    voucher['quota'] -= 1
    voucher['used_by'] = mac
    voucher['used_at'] = int(time.time())
    
    # Update client status
    if mac not in clients:
        clients[mac] = {
            'mac': mac,
            'ip': f"192.168.1.{len(clients) + 100}",
            'hostname': f"device-{mac.replace(':', '-')}",
            'first_seen': int(time.time()),
            'last_seen': int(time.time()),
            'is_guest': True,
            'authorized': False
        }
    
    clients[mac]['authorized'] = True
    clients[mac]['authorized_at'] = int(time.time())
    clients[mac]['authorized_expiry'] = int(time.time()) + (voucher['duration'] * 60)
    
    # Return success response
    return jsonify({'meta': {'rc': 'ok'}})

@mock_unifi_app.route('/api/s/<site>/stat/sta', methods=['GET'])
def get_clients(site):
    """Mock get clients endpoint"""
    if not session.get('authenticated'):
        return jsonify({'meta': {'rc': 'error', 'msg': 'Unauthorized'}}), 401
    
    # Return all clients in Unifi format
    return jsonify({
        'meta': {'rc': 'ok'},
        'data': list(clients.values())
    })

@mock_unifi_app.route('/register-client', methods=['POST'])
def register_client():
    """Special endpoint to register a mock client (not in real Unifi API)"""
    data = request.json
    mac = data.get('mac')
    
    if not mac:
        return jsonify({'success': False, 'error': 'Missing MAC address'}), 400
    
    # Register a new client
    clients[mac] = {
        'mac': mac,
        'ip': data.get('ip', f"192.168.1.{len(clients) + 100}"),
        'hostname': data.get('hostname', f"device-{mac.replace(':', '-')}"),
        'first_seen': int(time.time()),
        'last_seen': int(time.time()),
        'is_guest': True,
        'authorized': False
    }
    
    return jsonify({'success': True, 'client': clients[mac]})

@mock_unifi_app.route('/')
def index():
    """Mock index endpoint"""
    return """
    <html>
        <head><title>Mock Unifi Controller</title></head>
        <body>
            <h1>Mock Unifi Controller</h1>
            <p>This is a mock Unifi Controller API for testing purposes.</p>
            <h2>Registered Clients</h2>
            <pre id="clients"></pre>
            <h2>Vouchers</h2>
            <pre id="vouchers"></pre>
            
            <h2>Register New Client</h2>
            <form id="register-form">
                <div>
                    <label for="mac">MAC Address:</label>
                    <input type="text" id="mac" value="00:11:22:33:44:55" required>
                </div>
                <div>
                    <label for="hostname">Hostname:</label>
                    <input type="text" id="hostname" value="test-device">
                </div>
                <button type="submit">Register Client</button>
            </form>
            
            <script>
                // Fetch and display clients
                async function fetchClients() {
                    try {
                        const response = await fetch('/api/s/default/stat/sta', {
                            credentials: 'include'
                        });
                        const data = await response.json();
                        document.getElementById('clients').textContent = JSON.stringify(data.data, null, 2);
                    } catch (error) {
                        console.error('Error fetching clients:', error);
                    }
                }
                
                // Fetch and display vouchers
                async function fetchVouchers() {
                    try {
                        const response = await fetch('/api/s/default/stat/voucher', {
                            credentials: 'include'
                        });
                        const data = await response.json();
                        document.getElementById('vouchers').textContent = JSON.stringify(data.data, null, 2);
                    } catch (error) {
                        console.error('Error fetching vouchers:', error);
                    }
                }
                
                // Login first
                async function login() {
                    try {
                        const response = await fetch('/api/login', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json'
                            },
                            body: JSON.stringify({
                                username: 'admin',
                                password: 'password'
                            }),
                            credentials: 'include'
                        });
                        
                        if (response.ok) {
                            fetchClients();
                            fetchVouchers();
                        } else {
                            console.error('Login failed');
                        }
                    } catch (error) {
                        console.error('Error logging in:', error);
                    }
                }
                
                // Register client form
                document.getElementById('register-form').addEventListener('submit', async function(e) {
                    e.preventDefault();
                    
                    const mac = document.getElementById('mac').value;
                    const hostname = document.getElementById('hostname').value;
                    
                    try {
                        const response = await fetch('/register-client', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json'
                            },
                            body: JSON.stringify({
                                mac: mac,
                                hostname: hostname
                            })
                        });
                        
                        if (response.ok) {
                            alert('Client registered successfully');
                            fetchClients();
                        } else {
                            const error = await response.json();
                            alert(`Failed to register client: ${error.error}`);
                        }
                    } catch (error) {
                        console.error('Error registering client:', error);
                        alert('Failed to register client');
                    }
                });
                
                // Initialize
                login();
            </script>
        </body>
    </html>
    """

if __name__ == '__main__':
    mock_unifi_app.run(host='0.0.0.0', port=8443, debug=True)