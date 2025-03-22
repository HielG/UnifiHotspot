import os
import json
import logging
from datetime import datetime, timedelta
from flask import (
    render_template, request, redirect, url_for, 
    jsonify, flash, Blueprint, abort
)
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from app import app, db
from models import Admin, AirtimeOption, Transaction, Voucher
from config import COMPANY_NAME, APP_NAME

# Set up logging
logger = logging.getLogger(__name__)

@app.route('/admin')
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    """Admin dashboard page"""
    # Get stats for dashboard
    total_transactions = Transaction.query.count()
    completed_transactions = Transaction.query.filter_by(status='completed').count()
    failed_transactions = Transaction.query.filter_by(status='failed').count()
    pending_transactions = Transaction.query.filter_by(status='pending').count()
    
    # Calculate revenue
    revenue = db.session.query(db.func.sum(Transaction.amount)).filter_by(status='completed').scalar() or 0
    
    # Get recent transactions
    recent_transactions = Transaction.query.order_by(Transaction.created_at.desc()).limit(10).all()
    
    # Get active airtime options
    airtime_options = AirtimeOption.query.filter_by(active=True).all()
    
    return render_template('admin/dashboard.html',
                         total_transactions=total_transactions,
                         completed_transactions=completed_transactions,
                         failed_transactions=failed_transactions,
                         pending_transactions=pending_transactions,
                         revenue=revenue,
                         recent_transactions=recent_transactions,
                         airtime_options=airtime_options,
                         company_name=COMPANY_NAME,
                         app_name=APP_NAME)

@app.route('/admin/transactions')
@login_required
def admin_transactions():
    """Admin transactions page"""
    # Get page number from query parameters
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', '')
    
    # Base query
    query = Transaction.query
    
    # Apply status filter if provided
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    # Get paginated transactions
    transactions = query.order_by(Transaction.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/transactions.html',
                         transactions=transactions,
                         status_filter=status_filter,
                         company_name=COMPANY_NAME,
                         app_name=APP_NAME)

@app.route('/admin/airtime')
@login_required
def admin_airtime():
    """Admin airtime options management page"""
    # Get all airtime options
    options = AirtimeOption.query.order_by(AirtimeOption.duration).all()
    
    return render_template('admin/airtime.html',
                         options=options,
                         company_name=COMPANY_NAME,
                         app_name=APP_NAME)

@app.route('/admin/airtime/add', methods=['POST'])
@login_required
def admin_add_airtime():
    """Add a new airtime option"""
    name = request.form.get('name')
    duration = request.form.get('duration', type=int)
    price = request.form.get('price', type=float)
    
    if not name or not duration or not price:
        flash('All fields are required', 'danger')
        return redirect(url_for('admin_airtime'))
    
    option = AirtimeOption(
        name=name,
        duration=duration,
        price=price,
        active=True
    )
    db.session.add(option)
    db.session.commit()
    
    flash(f'Airtime option "{name}" added successfully', 'success')
    return redirect(url_for('admin_airtime'))

@app.route('/admin/airtime/update/<int:option_id>', methods=['POST'])
@login_required
def admin_update_airtime(option_id):
    """Update an existing airtime option"""
    option = AirtimeOption.query.get_or_404(option_id)
    
    name = request.form.get('name')
    duration = request.form.get('duration', type=int)
    price = request.form.get('price', type=float)
    active = 'active' in request.form
    
    if not name or not duration or not price:
        flash('All fields are required', 'danger')
        return redirect(url_for('admin_airtime'))
    
    option.name = name
    option.duration = duration
    option.price = price
    option.active = active
    option.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    flash(f'Airtime option "{name}" updated successfully', 'success')
    return redirect(url_for('admin_airtime'))

@app.route('/admin/airtime/delete/<int:option_id>', methods=['POST'])
@login_required
def admin_delete_airtime(option_id):
    """Delete an airtime option"""
    option = AirtimeOption.query.get_or_404(option_id)
    
    # Check if option is used in any transactions
    if Transaction.query.filter_by(airtime_option_id=option.id).first():
        flash(f'Cannot delete "{option.name}" because it is used in transactions', 'danger')
        return redirect(url_for('admin_airtime'))
    
    db.session.delete(option)
    db.session.commit()
    
    flash(f'Airtime option "{option.name}" deleted successfully', 'success')
    return redirect(url_for('admin_airtime'))

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page"""
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        admin = Admin.query.filter_by(username=username).first()
        
        if admin and check_password_hash(admin.password_hash, password):
            login_user(admin)
            admin.last_login = datetime.utcnow()
            db.session.commit()
            
            next_page = request.args.get('next')
            return redirect(next_page or url_for('admin_dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('admin/login.html',
                         company_name=COMPANY_NAME,
                         app_name=APP_NAME)

@app.route('/admin/logout')
@login_required
def admin_logout():
    """Admin logout"""
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('admin_login'))

@app.route('/admin/profile', methods=['GET', 'POST'])
@login_required
def admin_profile():
    """Admin profile page"""
    if request.method == 'POST':
        # Handle password change
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if not current_password or not new_password or not confirm_password:
            flash('All fields are required', 'danger')
            return redirect(url_for('admin_profile'))
        
        if new_password != confirm_password:
            flash('New passwords do not match', 'danger')
            return redirect(url_for('admin_profile'))
        
        if not check_password_hash(current_user.password_hash, current_password):
            flash('Current password is incorrect', 'danger')
            return redirect(url_for('admin_profile'))
        
        # Update password
        current_user.password_hash = generate_password_hash(new_password)
        db.session.commit()
        
        flash('Password updated successfully', 'success')
        return redirect(url_for('admin_profile'))
    
    return render_template('admin/profile.html',
                         admin=current_user,
                         company_name=COMPANY_NAME,
                         app_name=APP_NAME)

@app.route('/admin/transaction/<int:transaction_id>')
@login_required
def admin_transaction_detail(transaction_id):
    """Admin transaction detail page"""
    transaction = Transaction.query.get_or_404(transaction_id)
    
    # Get voucher if exists
    voucher = Voucher.query.filter_by(transaction_id=transaction.id).first()
    
    # Get airtime option
    option = AirtimeOption.query.get(transaction.airtime_option_id)
    
    return render_template('admin/transaction_detail.html',
                         transaction=transaction,
                         voucher=voucher,
                         option=option,
                         company_name=COMPANY_NAME,
                         app_name=APP_NAME)
