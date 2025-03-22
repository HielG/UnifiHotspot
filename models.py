from datetime import datetime
from app import db
from flask_login import UserMixin

class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)

class AirtimeOption(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    duration = db.Column(db.Integer, nullable=False)  # in minutes
    price = db.Column(db.Float, nullable=False)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference_id = db.Column(db.String(128), unique=True, nullable=False)
    mac_address = db.Column(db.String(17), nullable=False)
    client_ip = db.Column(db.String(45), nullable=False)
    airtime_option_id = db.Column(db.Integer, db.ForeignKey('airtime_option.id'), nullable=False)
    airtime_option = db.relationship('AirtimeOption')
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, completed, failed
    payment_method = db.Column(db.String(20), default='gcash')
    payment_details = db.Column(db.Text)  # JSON string with payment details
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    
    # Relationship with voucher
    voucher = db.relationship('Voucher', backref='transaction', uselist=False)

class Voucher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transaction.id'), nullable=False)
    code = db.Column(db.String(64), unique=True, nullable=False)
    unifi_id = db.Column(db.String(128))  # ID of voucher in Unifi Controller
    duration = db.Column(db.Integer, nullable=False)  # in minutes
    status = db.Column(db.String(20), default='active')  # active, used, expired
    used_by_mac = db.Column(db.String(17))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)
    used_at = db.Column(db.DateTime)
