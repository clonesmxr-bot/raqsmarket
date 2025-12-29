# app/extensions/database.py (COMPLETE VERSION WITH ALL MODELS)
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
import enum
import uuid
import secrets
import string

# Initialize SQLAlchemy
db = SQLAlchemy()
migrate = Migrate()

# ====================== ENUMS ======================

class ProductCategory(enum.Enum):
    ROBLOX_LIMITED = 'roblox_limited'
    GIFTCARD = 'giftcard'
    OTHER = 'other'

class OrderStatus(enum.Enum):
    PENDING_PAYMENT = 'pending_payment'
    PAID = 'paid'
    DELIVERING = 'delivering'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'

class DeliveryStatus(enum.Enum):
    PENDING = 'pending'
    IN_PROGRESS = 'in_progress'
    DELIVERED = 'delivered'
    FAILED = 'failed'

# ====================== MODELS ======================

class User(db.Model, UserMixin):
    """Users table - buyers & admins"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(50), unique=True, nullable=True)
    password_hash = db.Column(db.String(128), nullable=True)  # Can be null for Google OAuth users
    is_admin = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Google OAuth fields
    google_id = db.Column(db.String(100), unique=True, nullable=True)
    google_picture = db.Column(db.String(500), nullable=True)
    
    # Email verification fields
    email_verified = db.Column(db.Boolean, default=False)
    verification_code = db.Column(db.String(10), nullable=True)
    verification_code_expires = db.Column(db.DateTime, nullable=True)
    
    # Password reset fields
    reset_token = db.Column(db.String(100), nullable=True)
    reset_token_expires = db.Column(db.DateTime, nullable=True)
    
    # Security fields for 2FA
    last_login_ip = db.Column(db.String(45), nullable=True)
    last_login_at = db.Column(db.DateTime, nullable=True)
    two_factor_required = db.Column(db.Boolean, default=False)
    two_factor_code = db.Column(db.String(10), nullable=True)
    two_factor_code_expires = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    orders = db.relationship('Order', backref='user', lazy=True)
    carts = db.relationship('Cart', backref='user', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)
    
    def generate_verification_code(self):
        digits = string.digits
        code = ''.join(secrets.choice(digits) for _ in range(6))
        self.verification_code = code
        self.verification_code_expires = datetime.utcnow() + timedelta(minutes=10)
        return code
    
    def generate_reset_token(self):
        self.reset_token = str(uuid.uuid4())
        self.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
        return self.reset_token
    
    def generate_two_factor_code(self):
        digits = string.digits
        code = ''.join(secrets.choice(digits) for _ in range(6))
        self.two_factor_code = code
        self.two_factor_code_expires = datetime.utcnow() + timedelta(minutes=5)
        return code
    
    def verify_two_factor_code(self, code):
        if not self.two_factor_code or not self.two_factor_code_expires:
            return False
        if datetime.utcnow() > self.two_factor_code_expires:
            return False
        return self.two_factor_code == code
    
    def clear_two_factor_code(self):
        self.two_factor_code = None
        self.two_factor_code_expires = None
    
    def __repr__(self):
        return f'<User {self.email}>'


class Product(db.Model):
    """Products table"""
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    category = db.Column(db.Enum(ProductCategory), nullable=False)
    roblox_asset_id = db.Column(db.String(50), nullable=True)
    description = db.Column(db.Text, nullable=True)
    price_cents = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(10), default='USD')
    stock_quantity = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    image_url = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    cart_items = db.relationship('CartItem', backref='product', lazy=True)
    order_items = db.relationship('OrderItem', backref='product', lazy=True)
    
    @property
    def price_dollars(self):
        return self.price_cents / 100.0
    
    def __repr__(self):
        return f'<Product {self.name}>'


class Cart(db.Model):
    """Carts table - for server-side carts"""
    __tablename__ = 'carts'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    session_id = db.Column(db.String(128), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = db.relationship('CartItem', backref='cart', lazy=True, cascade='all, delete-orphan')
    
    def get_total(self):
        return sum(item.get_subtotal() for item in self.items)
    
    def __repr__(self):
        return f'<Cart {self.id}>'


class CartItem(db.Model):
    """Cart items table"""
    __tablename__ = 'cart_items'
    
    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('carts.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    
    def get_subtotal(self):
        product = Product.query.get(self.product_id)
        if product:
            return self.quantity * product.price_cents
        return 0
    
    def __repr__(self):
        return f'<CartItem {self.id} for Cart {self.cart_id}>'


class Order(db.Model):
    """Orders table"""
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    email = db.Column(db.String(120), nullable=False)
    total_cents = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(10), default='USD')
    status = db.Column(db.Enum(OrderStatus), default=OrderStatus.PENDING_PAYMENT)
    malum_payment_id = db.Column(db.String(128), nullable=True)
    malum_payment_status = db.Column(db.String(50), nullable=True)
    delivery_type = db.Column(db.String(50), nullable=True)
    roblox_username = db.Column(db.String(50), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')
    deliveries = db.relationship('Delivery', backref='order', lazy=True)
    
    @property
    def total_dollars(self):
        return self.total_cents / 100.0
    
    def __repr__(self):
        return f'<Order {self.id} - {self.status.value}>'


class OrderItem(db.Model):
    """Order items table - snapshot of products at purchase time"""
    __tablename__ = 'order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    product_name_snapshot = db.Column(db.String(100), nullable=False)
    price_cents_snapshot = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    
    @property
    def subtotal_dollars(self):
        return (self.price_cents_snapshot * self.quantity) / 100.0
    
    def __repr__(self):
        return f'<OrderItem {self.id} for Order {self.order_id}>'


class Delivery(db.Model):
    """Deliveries table - tracks order fulfillment"""
    __tablename__ = 'deliveries'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    handled_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    status = db.Column(db.Enum(DeliveryStatus), default=DeliveryStatus.PENDING)
    roblox_trade_id_or_proof = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    handler = db.relationship('User', backref='handled_deliveries')
    
    def __repr__(self):
        return f'<Delivery {self.id} - {self.status.value}>'


# ====================== INITIALIZATION ======================

def init_database(app):
    """Initialize database with Flask app."""
    db.init_app(app)
    migrate.init_app(app, db)
    
    # Create all tables within app context
    with app.app_context():
        db.create_all()
    
    return db