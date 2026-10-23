from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'super_admin' or 'manager'
    center_id = db.Column(db.Integer, db.ForeignKey('centers.id'), nullable=True)
    is_first_login = db.Column(db.Boolean, default=True)  # For onboarding tour
    payment_confirmed = db.Column(db.Boolean, default=False)  # Payment gate: must be True to access app
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    center = db.relationship('Center', backref='users', foreign_keys=[center_id])
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Center(db.Model):
    __tablename__ = 'centers'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200))
    phone_number = db.Column(db.String(20))
    current_balance = db.Column(db.Float, default=0.0)  # READ-ONLY for managers
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    inventories = db.relationship('Inventory', backref='center', lazy=True, cascade='all, delete-orphan')
    receipts = db.relationship('Receipt', backref='center', lazy=True, cascade='all, delete-orphan')
    payouts = db.relationship('ProductPayout', backref='center', lazy=True, cascade='all, delete-orphan')

class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    price = db.Column(db.Float, default=0.0, nullable=False)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    inventories = db.relationship('Inventory', backref='product', lazy=True, cascade='all, delete-orphan')
    payouts = db.relationship('ProductPayout', backref='product', lazy=True, cascade='all, delete-orphan')

class Inventory(db.Model):
    __tablename__ = 'inventory'
    
    id = db.Column(db.Integer, primary_key=True)
    center_id = db.Column(db.Integer, db.ForeignKey('centers.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, default=0)  # This is "Current Stock"
    
    __table_args__ = (db.UniqueConstraint('center_id', 'product_id', name='_center_product_uc'),)

class ProductPayout(db.Model):
    """Admin-defined payout per unit per product per center"""
    __tablename__ = 'product_payouts'
    
    id = db.Column(db.Integer, primary_key=True)
    center_id = db.Column(db.Integer, db.ForeignKey('centers.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    payout_per_unit = db.Column(db.Float, default=0.0)
    
    __table_args__ = (db.UniqueConstraint('center_id', 'product_id', name='_center_product_payout_uc'),)

class Receipt(db.Model):
    __tablename__ = 'receipts'
    
    id = db.Column(db.Integer, primary_key=True)
    center_id = db.Column(db.Integer, db.ForeignKey('centers.id'), nullable=False)
    
    # Receipt details
    customer_name = db.Column(db.String(100))
    customer_phone = db.Column(db.String(20))
    transaction_date = db.Column(db.Date)
    
    # Products sold (JSON: [{"product_id": 1, "quantity": 5, "unit_price": 10.0}, ...])
    items_json = db.Column(db.Text, nullable=False)
    
    # Totals
    calculated_total = db.Column(db.Float, default=0.0)  # Auto-calculated
    final_total = db.Column(db.Float, default=0.0)  # After override
    
    # Image proof
    proof_url = db.Column(db.String(500))
    # SHA-256 fingerprint of the raw image bytes – used for duplicate-image detection
    image_hash = db.Column(db.String(64), nullable=True, index=True)
    # True when manager submitted despite a duplicate warning – admin can investigate
    is_flagged_duplicate = db.Column(db.Boolean, default=False, nullable=False)

    
    # Status
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    reviewer = db.relationship('User', backref='reviewed_receipts', foreign_keys=[reviewed_by])
    
    def get_items(self):
        """Parse items JSON"""
        return json.loads(self.items_json) if self.items_json else []
    
    def set_items(self, items_list):
        """Set items JSON"""
        self.items_json = json.dumps(items_list)

class Withdrawal(db.Model):
    __tablename__ = 'withdrawals'
    
    id = db.Column(db.Integer, primary_key=True)
    center_id = db.Column(db.Integer, db.ForeignKey('centers.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    withdrawn_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    center = db.relationship('Center', backref='withdrawals')
    admin = db.relationship('User', backref='withdrawals_made')


