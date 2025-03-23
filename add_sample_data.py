import os
import sys
from datetime import datetime
from werkzeug.security import generate_password_hash

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the database model
from app import app, db
from models import Admin, AirtimeOption

def add_sample_admins():
    """Add sample admin accounts for testing"""
    # Check if admin account already exists
    if Admin.query.filter_by(username="admin").first():
        print("Admin account already exists")
        return
    
    # Create sample admin
    admin = Admin(
        username="admin",
        email="admin@example.com",
        password_hash=generate_password_hash("admin123"),
        created_at=datetime.utcnow()
    )
    
    db.session.add(admin)
    db.session.commit()
    print("Added sample admin account")

def add_sample_airtime_options():
    """Add sample airtime options for testing"""
    # Check if airtime options already exist
    if AirtimeOption.query.count() > 0:
        print("Airtime options already exist")
        return
    
    # Create sample airtime options
    options = [
        AirtimeOption(
            name="1 Hour",
            duration=60,  # 60 minutes
            price=20.00,
            active=True,
            created_at=datetime.utcnow()
        ),
        AirtimeOption(
            name="3 Hours",
            duration=180,  # 180 minutes
            price=50.00,
            active=True,
            created_at=datetime.utcnow()
        ),
        AirtimeOption(
            name="1 Day",
            duration=1440,  # 24 hours in minutes
            price=100.00,
            active=True,
            created_at=datetime.utcnow()
        ),
        AirtimeOption(
            name="1 Week",
            duration=10080,  # 7 days in minutes
            price=500.00,
            active=True,
            created_at=datetime.utcnow()
        ),
        AirtimeOption(
            name="1 Month",
            duration=43200,  # 30 days in minutes
            price=1500.00,
            active=True,
            created_at=datetime.utcnow()
        )
    ]
    
    for option in options:
        db.session.add(option)
    
    db.session.commit()
    print(f"Added {len(options)} sample airtime options")

if __name__ == "__main__":
    with app.app_context():
        # Add sample data
        add_sample_admins()
        add_sample_airtime_options()
        
        # Verify data was added
        admin_count = Admin.query.count()
        airtime_count = AirtimeOption.query.count()
        
        print(f"Database now has {admin_count} admins and {airtime_count} airtime options")