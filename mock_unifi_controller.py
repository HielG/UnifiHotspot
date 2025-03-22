import json
import time
import uuid
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

app = Flask(__name__)

# Mock database
mock_db = {
    'clients': {},  # MAC -> client info
    'vouchers': {},  # creation_time -> voucher info
    'authorized': set()  # Set of authorized MAC addresses
}

@app.route('/api/login', methods=['POST'])
def login():
    """Mock login endpoint"""
    # Accept any credentials
    return jsonify({
        'meta': {
            'rc': 'ok'
        },
        'data': {
            'token': 'mock-unifi-token-xyz'
        }
    })

@app.route('/api/s/<site>/cmd/hotspot', methods=['POST'])
def create_voucher(site):
    """Mock create voucher endpoint"""
    data = request.json
    
    # Validate request
    if 'cmd' not in data or data['cmd'] != 'create-voucher':
        return jsonify({'meta': {'rc': 'error', 'msg': 'Invalid command'}}), 400
    
    # Get duration in minutes
    minutes = data.get('expire', 60)  # Default to 60 minutes
    
    # Create a unique voucher code
    voucher_code = f"V-{uuid.uuid4().hex[:8].upper()}"
    
    # Creation time is used as the ID
    creation_time = int(time.time())
    
    # Calculate expiration time
    expires = creation_time + (minutes * 60)
    
    # Create voucher object
    voucher = {
        'id': str(uuid.uuid4()),
        'code': voucher_code,
        'create_time': creation_time,
        'expire_time': expires,
        'duration': minutes,
        'quota': 1,
        'used': 0,
        'note': data.get('note', '')
    }
    
    # Store in mock database
    mock_db['vouchers'][creation_time] = voucher
    
    return jsonify({
        'meta': {
            'rc': 'ok'
        },
        'data': [
            {
                'create_time': creation_time,
                'code': voucher_code,
                'id': voucher['id'],
                'duration': minutes
            }
        ]
    })

@app.route('/api/s/<site>/stat/voucher', methods=['GET'])
def get_vouchers(site):
    """Mock get vouchers endpoint"""
    # Return all vouchers
    vouchers = list(mock_db['vouchers'].values())
    
    return jsonify({
        'meta': {
            'rc': 'ok'
        },
        'data': vouchers
    })

@app.route('/api/s/<site>/cmd/stamgr', methods=['POST'])
def authorize_client(site):
    """Mock authorize client endpoint"""
    data = request.json
    
    # Validate request
    if 'cmd' not in data or data['cmd'] != 'authorize-guest':
        return jsonify({'meta': {'rc': 'error', 'msg': 'Invalid command'}}), 400
    
    mac = data.get('mac')
    voucher_code = data.get('voucher')
    
    if not mac or not voucher_code:
        return jsonify({'meta': {'rc': 'error', 'msg': 'Missing MAC or voucher'}}), 400
    
    # Check if client exists
    if mac not in mock_db['clients']:
        return jsonify({'meta': {'rc': 'error', 'msg': 'Client not found'}}), 404
    
    # Find voucher by code
    found_voucher = None
    for voucher in mock_db['vouchers'].values():
        if voucher['code'] == voucher_code:
            found_voucher = voucher
            break
    
    if not found_voucher:
        return jsonify({'meta': {'rc': 'error', 'msg': 'Voucher not found'}}), 404
    
    # Check if voucher is still valid
    current_time = int(time.time())
    if current_time > found_voucher['expire_time']:
        return jsonify({'meta': {'rc': 'error', 'msg': 'Voucher expired'}}), 400
    
    # Check if voucher has been used
    if found_voucher['used'] >= found_voucher['quota']:
        return jsonify({'meta': {'rc': 'error', 'msg': 'Voucher already used'}}), 400
    
    # Mark voucher as used
    found_voucher['used'] += 1
    
    # Mark client as authorized
    mock_db['clients'][mac]['authorized'] = True
    mock_db['authorized'].add(mac)
    
    return jsonify({
        'meta': {
            'rc': 'ok'
        },
        'data': []
    })

@app.route('/api/s/<site>/stat/sta', methods=['GET'])
def get_clients(site):
    """Mock get clients endpoint"""
    # Return all clients
    clients = list(mock_db['clients'].values())
    
    return jsonify({
        'meta': {
            'rc': 'ok'
        },
        'data': clients
    })

@app.route('/register_client', methods=['POST'])
def register_client():
    """Special endpoint to register a mock client (not in real Unifi API)"""
    data = request.json
    
    if not data or 'mac' not in data:
        return jsonify({'error': 'MAC address required'}), 400
    
    mac = data['mac']
    ip = data.get('ip', '192.168.1.100')
    ap = data.get('ap', 'aa:bb:cc:dd:ee:ff')
    
    # Create client info
    client_info = {
        'mac': mac,
        'ip': ip,
        'ap_mac': ap,
        'hostname': f'Device-{mac[-6:]}',
        'authorized': False,
        'first_seen': int(time.time()),
        'last_seen': int(time.time()),
        'oui': 'UnknownVendor'
    }
    
    # Store in mock database
    mock_db['clients'][mac] = client_info
    
    return jsonify({
        'success': True,
        'message': f'Client {mac} registered successfully'
    })

@app.route('/')
def index():
    """Mock index endpoint"""
    return """
    <h1>Mock Unifi Controller API</h1>
    <p>This is a mock Unifi Controller API for testing purposes.</p>
    <h2>Registered Clients</h2>
    <pre>{}</pre>
    <h2>Generated Vouchers</h2>
    <pre>{}</pre>
    <h2>Authorized MACs</h2>
    <pre>{}</pre>
    """.format(
        json.dumps(mock_db['clients'], indent=2),
        json.dumps(mock_db['vouchers'], indent=2),
        list(mock_db['authorized'])
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8443, debug=True)