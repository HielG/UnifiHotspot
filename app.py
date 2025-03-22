import os
import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from flask_cors import CORS
from flask_login import LoginManager

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Create SQLAlchemy base class
class Base(DeclarativeBase):
    pass

# Initialize database
db = SQLAlchemy(model_class=Base)

# Create Flask app
app = Flask(__name__)

# Set app configuration
app.secret_key = os.environ.get("SESSION_SECRET")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///wifi_hotspot.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# Initialize database with app
db.init_app(app)

# Set up CORS
CORS(app)

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'admin_login'

# Import routes after initializing app to avoid circular imports
with app.app_context():
    # Import models first to ensure they're registered before creating tables
    from models import Admin, AirtimeOption, Transaction, Voucher
    
    # Create database tables if they don't exist
    db.create_all()
    
    # Import routes
    import routes
    import admin_routes
    
    # Configure login manager loader function
    @login_manager.user_loader
    def load_user(user_id):
        return Admin.query.get(int(user_id))

    # Check if default admin account exists, if not create one
    if not Admin.query.filter_by(username='admin').first():
        from werkzeug.security import generate_password_hash
        default_admin = Admin(
            username='admin',
            email='admin@example.com',
            password_hash=generate_password_hash('admin123')  # Should be changed immediately
        )
        db.session.add(default_admin)
        
        # Add default airtime options
        options = [
            AirtimeOption(name='1 Hour', duration=60, price=20.00, active=True),
            AirtimeOption(name='3 Hours', duration=180, price=50.00, active=True),
            AirtimeOption(name='1 Day', duration=1440, price=100.00, active=True),
            AirtimeOption(name='1 Week', duration=10080, price=500.00, active=True),
        ]
        for option in options:
            db.session.add(option)
            
        db.session.commit()
        logger.info("Created default admin account and airtime options")
