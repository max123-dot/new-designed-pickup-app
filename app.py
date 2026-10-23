from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from functools import wraps
from models import db, User, Center, Product, Inventory, ProductPayout, Receipt, Withdrawal
from logic import (
    allocate_stock, deduct_stock, get_stock_analytics, approve_receipt, reject_receipt,
    withdraw_balance, set_product_payout, delete_receipt,
    check_duplicate_receipt, find_receipt_by_image_hash,
    StockError, PayoutError, DuplicateReceiptError
)
from config import Config
from datetime import datetime, date
import json
import os
import hashlib
import storage

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
db.init_app(app)



# Initialize Supabase Storage
try:
    storage.init_storage(app)
except Exception as e:
    print(f"Warning: Supabase Storage initialization failed: {e}")
    print("Image uploads will not work until SUPABASE_URL and SUPABASE_KEY are configured.")

# ============= PAYMENT GATE =============

PAYSTACK_PAYMENT_URL = 'https://paystack.shop/pay/5r4vp22iky'

# Endpoints always accessible without payment confirmation
PAYMENT_GATE_EXEMPT = {
    'login', 'logout', 'index', 'payment_gate', 'static',
    'owner_dashboard', 'privacy_policy', 'terms_conditions', 'pricing'  # owner's own dashboard is also exempt
}

@app.before_request
def payment_gate_check():
    """Block all non-owner users who haven't had payment confirmed."""
    endpoint = request.endpoint
    # Always allow static files and exempted routes
    if endpoint is None or endpoint in PAYMENT_GATE_EXEMPT:
        return
    # Only check logged-in users
    if 'user_id' not in session:
        return
    # ONLY the owner role bypasses the payment gate permanently
    if session.get('role') == 'owner':
        return
    # Everyone else (super_admin AND manager) must have payment confirmed
    user = User.query.get(session['user_id'])
    if user and not user.payment_confirmed:
        return redirect(url_for('payment_gate'))

@app.route('/payment-required')
def payment_gate():
    """Shown to users whose payment hasn't been confirmed yet."""
    return render_template('payment_gate.html', paystack_url=PAYSTACK_PAYMENT_URL)

# ============= AUTH DECORATORS =============

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def owner_required(f):
    """Only the 'owner' role can access this route."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or user.role != 'owner':
            flash('Access denied. Owner only.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Super admin OR owner can access this route."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or user.role not in ('super_admin', 'owner'):
            flash('Access denied. Admin only.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def manager_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or user.role != 'manager':
            flash('Access denied. Manager only.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ============= AUTH ROUTES =============

@app.route('/')
def index():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user.role == 'owner':
            return redirect(url_for('owner_dashboard'))
        elif user.role == 'super_admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('manager_dashboard'))
    return render_template('homepage.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        # Fallback to case-insensitive and stripped matching if exact match fails
        if not user and username:
            from sqlalchemy import func
            user = User.query.filter(func.lower(func.trim(User.username)) == username.strip().lower()).first()
        
        # Check both exact password and trimmed password due to mobile keyboards adding spaces
        if user and (user.check_password(password) or (password and user.check_password(password.strip()))):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session['is_first_login'] = user.is_first_login  # For onboarding tour
            
            if user.role == 'owner':
                return redirect(url_for('owner_dashboard'))
            elif user.role == 'super_admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('manager_dashboard'))
        else:
            flash('Invalid credentials', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))

@app.route('/test-sidebar')
def test_sidebar():
    return render_template('sidebar_toggle_test.html')

@app.route('/privacy-policy')
def privacy_policy():
    return render_template('legal/privacy_policy.html')

@app.route('/terms-and-conditions')
def terms_conditions():
    return render_template('legal/terms_and_conditions.html')

@app.route('/pricing')
def pricing():
    return render_template('pricing.html')

# ============= ADMIN ROUTES =============

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():


    centers = Center.query.all()
    total_balance = sum(c.current_balance for c in centers)
    total_centers = len(centers)
    pending_receipts = Receipt.query.filter_by(status='pending').count()
    
    return render_template('super_admin/dashboard.html',
                         centers=centers,
                         total_balance=total_balance,
                         total_centers=total_centers,
                         pending_receipts=pending_receipts)



@app.route('/admin/centers')
@admin_required
def admin_centers():
    centers = Center.query.all()
    return render_template('super_admin/centers.html', centers=centers)

@app.route('/admin/centers/<int:center_id>/analytics')
@admin_required
def admin_center_analytics(center_id):
    center = Center.query.get_or_404(center_id)
    all_products = Product.query.all()
    
    # Calculate stock analytics for each product using the existing logic
    products = []
    total_allocated = 0
    total_dispatched = 0
    total_current = 0
    
    for product in all_products:
        stats = get_stock_analytics(center_id, product.id)
        
        # Only include products that have been allocated to this center
        if stats['allocated'] > 0:
            products.append({
                'product_name': product.name,
                'quantity': stats['current'],
                'allocated': stats['allocated'],
                'dispatched': stats['dispatched']
            })
            
            total_allocated += stats['allocated']
            total_dispatched += stats['dispatched']
            total_current += stats['current']
    
    # Date range for display
    from datetime import datetime
    date_range = f"As of {datetime.now().strftime('%B %d, %Y')}"
    
    return render_template('super_admin/stock_analytics.html',
                         center=center,
                         products=products,
                         total_allocated=total_allocated,
                         total_dispatched=total_dispatched,
                         current_stock=total_current,
                         date_range=date_range)

@app.route('/admin/centers/create', methods=['GET', 'POST'])
@admin_required
def admin_center_create():
    if request.method == 'POST':
        center = Center(
            name=request.form.get('name'),
            location=request.form.get('location'),
            phone_number=request.form.get('phone_number')
        )
        db.session.add(center)
        db.session.commit()
        flash(f'Center "{center.name}" created successfully', 'success')
        return redirect(url_for('admin_centers'))
    
    return render_template('super_admin/center_create.html')

@app.route('/admin/centers/<int:center_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_center_edit(center_id):
    center = Center.query.get_or_404(center_id)
    
    if request.method == 'POST':
        center.name = request.form.get('name')
        center.location = request.form.get('location')
        center.phone_number = request.form.get('phone_number')
        db.session.commit()
        flash(f'Center "{center.name}" updated', 'success')
        return redirect(url_for('admin_centers'))
    
    return render_template('super_admin/center_edit.html', center=center)

@app.route('/admin/products')
@admin_required
def admin_products():
    products = Product.query.all()
    return render_template('super_admin/products.html', products=products)

@app.route('/admin/products/create', methods=['GET', 'POST'])
@admin_required
def admin_product_create():
    if request.method == 'POST':
        product = Product(
            name=request.form.get('name'),
            price=float(request.form.get('price', 0)),
            description=request.form.get('description', ''),
            image_url=request.form.get('image_url', '')
        )
        db.session.add(product)
        db.session.commit()
        flash(f'Product "{product.name}" created successfully', 'success')
        return redirect(url_for('admin_products'))
    
    return render_template('super_admin/products_create.html')

@app.route('/admin/products/<int:product_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_product_edit(product_id):
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.price = float(request.form.get('price', 0))
        product.description = request.form.get('description', '')
        product.image_url = request.form.get('image_url', '')
        db.session.commit()
        flash(f'Product "{product.name}" updated successfully', 'success')
        return redirect(url_for('admin_products'))
    
    return render_template('super_admin/products_edit.html', product=product)

@app.route('/admin/products/<int:product_id>/delete', methods=['POST'])
@admin_required
def admin_product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    product_name = product.name
    
    try:
        db.session.delete(product)
        db.session.commit()
        flash(f'Product "{product_name}" deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting product: {str(e)}', 'danger')
    
    return redirect(url_for('admin_products'))


@app.route('/admin/stock')
@admin_required
def admin_stock():
    centers = Center.query.all()
    products = Product.query.all()
    
    # Calculate statistics for the stock page
    total_stock_units = sum([inv.quantity for inv in Inventory.query.all()])
    pending_allocations = 0  # Since we don't have a pending status, set to 0
    critical_low_stock = Inventory.query.filter(Inventory.quantity < 10).count()
    
    return render_template('super_admin/stock.html', 
                         centers=centers, 
                         products=products,
                         total_stock_units=total_stock_units,
                         pending_allocations=pending_allocations,
                         critical_low_stock=critical_low_stock)

@app.route('/admin/stock/allocate', methods=['POST'])
@admin_required
def admin_stock_allocate():
    try:
        # Get JSON data from request
        data = request.get_json()
        
        center_id = int(data.get('center_id'))
        product_name = data.get('product_name')
        quantity = int(data.get('quantity'))
        
        # Get or create the product
        product = Product.query.filter_by(name=product_name).first()
        if not product:
            product = Product(name=product_name)
            db.session.add(product)
            db.session.commit()  # Commit the product first
        
        # Allocate stock (this function handles its own commit)
        inventory = allocate_stock(center_id, product.id, quantity)
        
        center = Center.query.get(center_id)
        
        return jsonify({
            'success': True,
            'message': f'Allocated {quantity} units of {product.name} to {center.name}',
            'inventory_id': inventory.id,
            'current_stock': inventory.quantity
        })
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()  # Print full error to terminal for debugging
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/admin/stock/deduct', methods=['POST'])
@admin_required
def admin_stock_deduct():
    try:
        # Get JSON data from request
        data = request.get_json()
        
        center_id = int(data.get('center_id'))
        product_name = data.get('product_name')
        quantity = int(data.get('quantity'))
        
        # Get the product
        product = Product.query.filter_by(name=product_name).first()
        if not product:
            return jsonify({
                'success': False,
                'error': f'Product "{product_name}" not found'
            }), 404
        
        # Deduct stock (this function handles its own commit)
        inventory = deduct_stock(center_id, product.id, quantity)
        
        center = Center.query.get(center_id)
        
        return jsonify({
            'success': True,
            'message': f'Deducted {quantity} units of {product.name} from {center.name}',
            'inventory_id': inventory.id,
            'current_stock': inventory.quantity
        })
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()  # Print full error to terminal for debugging
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/admin/centers/<int:center_id>/analytics')
@admin_required
def admin_stock_analytics(center_id):
    center = Center.query.get_or_404(center_id)
    products = Product.query.all()
    
    analytics = []
    for product in products:
        stats = get_stock_analytics(center_id, product.id)
        analytics.append({
            'product': product,
            'current': stats['current'],
            'dispatched': stats['dispatched'],
            'allocated': stats['allocated']
        })
    
    return render_template('super_admin/stock_analytics.html',
                         center=center,
                         analytics=analytics)

@app.route('/admin/payouts')
@admin_required
def admin_payouts():
    centers = Center.query.all()
    return render_template('super_admin/payouts.html', centers=centers)

@app.route('/admin/payouts/<int:center_id>', methods=['GET', 'POST'])
@admin_required
def admin_payout_edit(center_id):
    center = Center.query.get_or_404(center_id)
    products = Product.query.all()
    
    if request.method == 'POST':
        try:
            for product in products:
                payout_value = request.form.get(f'payout_{product.id}')
                if payout_value:
                    payout_per_unit = float(payout_value)
                    set_product_payout(center_id, product.id, payout_per_unit)
            
            flash(f'Payout rates updated for {center.name}', 'success')
            return redirect(url_for('admin_payouts'))
        except (ValueError, PayoutError) as e:
            flash(str(e), 'danger')
    
    # Get existing payouts
    payouts = {}
    for product in products:
        payout = ProductPayout.query.filter_by(
            center_id=center_id,
            product_id=product.id
        ).first()
        payouts[product.id] = payout.payout_per_unit if payout else 0.0
    
    return render_template('super_admin/payout_edit.html',
                         center=center,
                         products=products,
                         payouts=payouts)

@app.route('/admin/receipts')
@admin_required
def admin_receipts():
    status_filter = request.args.get('status', 'pending')
    
    # Get counts for tab labels
    pending_count = Receipt.query.filter_by(status='pending').count()
    duplicate_count = Receipt.query.filter_by(is_flagged_duplicate=True).count()
    
    # Filter receipts based on status
    query = Receipt.query
    if status_filter == 'duplicate':
        query = query.filter_by(is_flagged_duplicate=True)
    elif status_filter != 'all':
        query = query.filter_by(status=status_filter)
    
    receipts = query.order_by(Receipt.created_at.desc()).all()
    
    return render_template('super_admin/receipt_review.html', 
                         receipts=receipts,
                         status_filter=status_filter,
                         pending_count=pending_count,
                         duplicate_count=duplicate_count)

@app.route('/admin/receipts/<int:receipt_id>')
@admin_required
def admin_receipt_detail(receipt_id):
    receipt = Receipt.query.get_or_404(receipt_id)
    
    # Parse the items JSON to get product details
    items = receipt.get_items()
    
    # Enrich items with product names
    enriched_items = []
    for item in items:
        product = Product.query.get(item.get('product_id'))
        enriched_items.append({
            'product_name': product.name if product else 'Unknown Product',
            'quantity': item.get('quantity', 0),
            'unit_price': item.get('unit_price', 0.0),
            'subtotal': item.get('quantity', 0) * item.get('unit_price', 0.0)
        })
    
    # Check if price was overridden
    price_overridden = abs(receipt.calculated_total - receipt.final_total) > 0.01
    
    return render_template('super_admin/receipt_detail.html',
                         receipt=receipt,
                         items=enriched_items,
                         price_overridden=price_overridden)


@app.route('/admin/receipts/<int:receipt_id>/approve', methods=['POST'])
@admin_required
def admin_receipt_approve(receipt_id):
    try:
        result = approve_receipt(receipt_id, session['user_id'])
        return jsonify({
            'success': True,
            'message': f'Receipt approved. Payout: ${result["payout_added"]:.2f}'
        })
    except StockError as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/admin/receipts/<int:receipt_id>/reject', methods=['POST'])
@admin_required
def admin_receipt_reject(receipt_id):
    try:
        reject_receipt(receipt_id, session['user_id'])
        return jsonify({
            'success': True,
            'message': 'Receipt rejected'
        })
    except StockError as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/admin/receipts/<int:receipt_id>/delete', methods=['POST'])
@admin_required
def admin_receipt_delete(receipt_id):
    try:
        result = delete_receipt(receipt_id)
        return jsonify(result)
    except StockError as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/admin/finances')
@admin_required
def admin_finances():
    centers = Center.query.all()
    
    # Calculate total balance across all centers
    total_balance = sum(c.current_balance for c in centers)
    
    # Calculate total withdrawn
    total_withdrawn = sum(w.amount for w in Withdrawal.query.all())
    
    return render_template('super_admin/finances.html', 
                         all_centers=centers,
                         total_balance=total_balance,
                         total_withdrawn=total_withdrawn)

@app.route('/admin/finances/<int:center_id>/withdraw', methods=['POST'])
@admin_required
def admin_withdraw(center_id):
    try:
        result = withdraw_balance(center_id, session['user_id'])
        return jsonify({
            'success': True,
            'message': f'Withdrawn ${result["amount_withdrawn"]:.2f}'
        })
    except PayoutError as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/admin/withdrawals')
@admin_required
def admin_withdrawals():
    withdrawals = Withdrawal.query.order_by(Withdrawal.created_at.desc()).all()
    return render_template('super_admin/withdrawals.html', withdrawals=withdrawals)

@app.route('/admin/users')
@admin_required
def admin_users():
    role_filter = request.args.get('role')
    center_filter = request.args.get('center_id')
    
    query = User.query
    
    if role_filter:
        query = query.filter_by(role=role_filter)
    
    if center_filter:
        query = query.filter_by(center_id=center_filter)
    
    users = query.all()
    centers = Center.query.all()
    
    return render_template('super_admin/users.html', users=users, centers=centers)

@app.route('/admin/users/create', methods=['GET', 'POST'])
@admin_required
def admin_user_create():
    if request.method == 'POST':
        username = request.form.get('username')
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash(f'Username "{username}" already exists', 'danger')
            return redirect(url_for('admin_user_create'))

        user = User(
            username=username,
            role=request.form.get('role')
        )
        user.set_password(request.form.get('password'))
        
        if user.role == 'manager':
            user.center_id = request.form.get('center_id')
        
        db.session.add(user)
        db.session.commit()
        flash(f'User "{user.username}" created', 'success')
        return redirect(url_for('admin_users'))
    
    centers = Center.query.all()
    return render_template('super_admin/user_create.html', centers=centers)

@app.route('/admin/users/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_user_edit(user_id):
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        new_username = request.form.get('username')
        # Check if username exists for other users
        existing_user = User.query.filter(User.username == new_username, User.id != user_id).first()
        if existing_user:
            flash(f'Username "{new_username}" already exists', 'danger')
            return redirect(url_for('admin_user_edit', user_id=user_id))

        user.username = new_username
        user.role = request.form.get('role')
        
        # Handle password update only if provided
        password = request.form.get('password')
        if password:
            user.set_password(password)
        
        if user.role == 'manager':
            user.center_id = request.form.get('center_id')
        else:
            user.center_id = None
            
        db.session.commit()
        flash(f'User "{user.username}" updated', 'success')
        return redirect(url_for('admin_users'))
    
    centers = Center.query.all()
    return render_template('super_admin/user_edit.html', user=user, centers=centers)

@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def admin_user_delete(user_id):
    if user_id == session['user_id']:
        flash("You cannot delete yourself!", "danger")
        return redirect(url_for('admin_users'))

    user = User.query.get_or_404(user_id)
    # Optional: Check if user has related records effectively, though DB integrity might handle or error out
    # For now, let's assume standard deletion. If there are FK constraints, it might fail.
    try:
        db.session.delete(user)
        db.session.commit()
        flash(f'User "{user.username}" deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user: {str(e)}', 'danger')
        
    return redirect(url_for('admin_users'))

# ============= API ROUTES =============

@app.route('/api/complete-tour', methods=['POST'])
@login_required
def complete_tour():
    """Mark the user's onboarding tour as completed"""
    try:
        user = User.query.get(session['user_id'])
        if user:
            user.is_first_login = False
            db.session.commit()
            session['is_first_login'] = False
            return jsonify({'success': True, 'message': 'Tour completed'})
        return jsonify({'success': False, 'error': 'User not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/users/<int:user_id>/confirm-payment', methods=['POST'])
@owner_required
def confirm_user_payment(user_id):
    """Owner only: confirm payment – grants app access to any user."""
    try:
        user = User.query.get_or_404(user_id)
        if user.role == 'owner':
            return jsonify({'success': False, 'error': 'Cannot modify owner account'}), 400
        user.payment_confirmed = True
        db.session.commit()
        return jsonify({'success': True, 'message': f'Payment confirmed for {user.username}', 'payment_confirmed': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/users/<int:user_id>/revoke-payment', methods=['POST'])
@owner_required
def revoke_user_payment(user_id):
    """Owner only: revoke payment – blocks app access for any non-owner user."""
    try:
        user = User.query.get_or_404(user_id)
        if user.role == 'owner':
            return jsonify({'success': False, 'error': 'Cannot modify owner account'}), 400
        user.payment_confirmed = False
        db.session.commit()
        return jsonify({'success': True, 'message': f'Payment revoked for {user.username}', 'payment_confirmed': False})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/users/<int:user_id>/change-password', methods=['POST'])
@owner_required
def change_user_password(user_id):
    """Owner only: change any user's password."""
    try:
        data = request.get_json()
        new_password = data.get('new_password')
        if not new_password or not new_password.strip():
            return jsonify({'success': False, 'error': 'New password is required'}), 400
            
        new_password = new_password.strip()
            
        user = User.query.get_or_404(user_id)
        if user.role == 'owner':
            return jsonify({'success': False, 'error': 'Cannot change owner password from here'}), 400
            
        user.set_password(new_password)
        db.session.commit()
        return jsonify({'success': True, 'message': f'Password updated for {user.username}'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

# ============= OWNER ROUTES =============

@app.route('/owner/dashboard')
@owner_required
def owner_dashboard():
    """Owner-only overview dashboard."""
    all_users = User.query.filter(User.role != 'owner').all()
    confirmed_count = sum(1 for u in all_users if u.payment_confirmed)
    pending_count = len(all_users) - confirmed_count
    
    total_centers = Center.query.count()
    total_system_balance = sum(c.current_balance for c in Center.query.all())
    total_withdrawn = sum(w.amount for w in Withdrawal.query.all())
    pending_receipts = Receipt.query.filter_by(status='pending').count()
    
    return render_template('owner/dashboard.html',
                           users_count=len(all_users),
                           confirmed_count=confirmed_count,
                           pending_count=pending_count,
                           total_centers=total_centers,
                           total_system_balance=total_system_balance,
                           total_withdrawn=total_withdrawn,
                           pending_receipts=pending_receipts)

@app.route('/owner/users')
@owner_required
def owner_users():
    """Owner-only user management page."""
    all_users = User.query.filter(User.role != 'owner').order_by(User.role, User.username).all()
    confirmed_count = sum(1 for u in all_users if u.payment_confirmed)
    pending_count = len(all_users) - confirmed_count
    return render_template('owner/users.html',
                           users=all_users,
                           confirmed_count=confirmed_count,
                           pending_count=pending_count)

@app.route('/owner/analytics')
@owner_required
def owner_analytics():
    """Owner-only system-wide analytics."""
    centers = Center.query.all()
    products = Product.query.all()
    
    # Simple summary for each center
    center_stats = []
    for center in centers:
        # Sum of current stock units
        stock_units = sum(inv.quantity for inv in Inventory.query.filter_by(center_id=center.id).all())
        # Recent receipts
        receipt_count = Receipt.query.filter_by(center_id=center.id).count()
        
        center_stats.append({
            'name': center.name,
            'balance': center.current_balance,
            'stock_units': stock_units,
            'receipt_count': receipt_count
        })
        
    return render_template('owner/analytics.html', center_stats=center_stats)

@app.route('/owner/settings')
@owner_required
def owner_settings():
    """Owner-only system settings."""
    return render_template('owner/settings.html')

# ============= MANAGER ROUTES =============

@app.route('/manager/dashboard')
@manager_required
def manager_dashboard():
    user = User.query.get(session['user_id'])
    center = user.center
    
    # Get stock for this center
    inventories = Inventory.query.filter_by(center_id=center.id).all()
    
    # Calculate stock analytics across all products for this center
    total_allocated = 0
    total_dispatched = 0
    current_stock = 0
    
    for inv in inventories:
        stats = get_stock_analytics(center.id, inv.product_id)
        total_allocated += stats['allocated']
        total_dispatched += stats['dispatched']
        current_stock += stats['current']
    
    # Receipt statistics
    pending_count = Receipt.query.filter_by(
        center_id=center.id,
        status='pending'
    ).count()
    
    recent_receipts = Receipt.query.filter_by(
        center_id=center.id
    ).order_by(Receipt.created_at.desc()).limit(5).all()
    
    # Inventory statistics
    inventory_count = len(inventories)
    low_stock_count = sum(1 for inv in inventories if inv.quantity < 10)
    
    return render_template('manager/dashboard.html',
                         center=center,
                         inventories=inventories,
                         total_allocated=total_allocated,
                         total_dispatched=total_dispatched,
                         current_stock=current_stock,
                         pending_count=pending_count,
                         recent_receipts=recent_receipts,
                         inventory_count=inventory_count,
                         low_stock_count=low_stock_count)

@app.route('/manager/inventory')
@manager_required
def manager_inventory():
    user = User.query.get(session['user_id'])
    center = Center.query.get(user.center_id)
    inventory_items = Inventory.query.filter_by(center_id=user.center_id).all()
    return render_template('manager/inventory.html', inventory_items=inventory_items, center=center)

# ── Duplicate-check API (called by the upload form via fetch) ──────────────
@app.route('/manager/receipts/check-duplicate', methods=['POST'])
@manager_required
def manager_check_duplicate():
    """JSON endpoint: returns duplicate detection result without saving anything."""
    user = User.query.get(session['user_id'])
    data = request.get_json(force=True, silent=True) or {}

    customer_name     = (data.get('customer_name') or '').strip()
    transaction_date_str = data.get('transaction_date', '')
    items             = data.get('items', [])

    if not customer_name or not transaction_date_str or not items:
        return jsonify({'is_duplicate': False, 'matches': []})

    try:
        transaction_date = datetime.strptime(transaction_date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'is_duplicate': False, 'matches': [], 'error': 'Invalid date'})

    result = check_duplicate_receipt(
        center_id        = user.center_id,
        customer_name    = customer_name,
        transaction_date = transaction_date,
        items            = items
    )
    return jsonify(result)


# ── Image-hash duplicate check (fires on file select, before any upload) ──────
@app.route('/manager/receipts/check-image-hash', methods=['POST'])
@manager_required
def manager_check_image_hash():
    """JSON endpoint: checks whether an image SHA-256 hash already exists in this center."""
    user = User.query.get(session['user_id'])
    data = request.get_json(force=True, silent=True) or {}

    image_hash = (data.get('image_hash') or '').strip().lower()
    if len(image_hash) != 64:  # SHA-256 hex is always 64 chars
        return jsonify({'is_duplicate': False, 'matches': []})

    matches = find_receipt_by_image_hash(user.center_id, image_hash)
    return jsonify({
        'is_duplicate': len(matches) > 0,
        'matches':      matches
    })


@app.route('/manager/upload-receipt', methods=['GET', 'POST'])
@manager_required
def manager_upload_receipt():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        try:
            # Parse form data
            customer_name = request.form.get('customer_name')
            customer_phone = request.form.get('customer_phone')
            transaction_date_str = request.form.get('transaction_date')
            transaction_date = datetime.strptime(transaction_date_str, '%Y-%m-%d').date() if transaction_date_str else date.today()
            
            # Parse items (multi-product)
            items_json = request.form.get('items_json')
            items = json.loads(items_json) if items_json else []
            
            calculated_total = float(request.form.get('calculated_total', 0))
            final_total = float(request.form.get('final_total', calculated_total))
            
            # ── Duplicate detection (skippable if user explicitly confirms) ──
            confirm_duplicate = request.form.get('confirm_duplicate') == '1'

            # Read image bytes now so we can hash them and include in dup check
            image_bytes = b''
            image_hash  = None
            image_file  = None
            if 'receipt_image' in request.files:
                image_file = request.files['receipt_image']
                if image_file and image_file.filename:
                    image_bytes = image_file.read()
                    image_hash  = hashlib.sha256(image_bytes).hexdigest()
                    # Rewind so the upload function can read it again
                    image_file.stream.seek(0)

            if not confirm_duplicate:
                dup = check_duplicate_receipt(
                    center_id        = user.center_id,
                    customer_name    = customer_name,
                    transaction_date = transaction_date,
                    items            = items,
                    image_hash       = image_hash
                )
                if dup['is_duplicate']:
                    sources = list({m.get('source', 'metadata') for m in dup['matches']})
                    source_label = 'image & metadata' if len(sources) > 1 else sources[0]
                    return jsonify({
                        'duplicate': True,
                        'matches':   dup['matches'],
                        'source':    source_label
                    }), 409

            # Handle image upload to Supabase Storage
            proof_url = ''
            if image_file and image_file.filename:
                try:
                    proof_url = storage.upload_receipt_image(image_file, user.center_id)
                except Exception as upload_error:
                    flash(f'Warning: Image upload failed - {str(upload_error)}', 'warning')
            
            receipt = Receipt(
                center_id=user.center_id,
                customer_name=customer_name,
                customer_phone=customer_phone,
                transaction_date=transaction_date,
                calculated_total=calculated_total,
                final_total=final_total,
                proof_url=proof_url,
                image_hash=image_hash,
                # Flag as duplicate if manager bypassed the duplicate warning
                is_flagged_duplicate=confirm_duplicate
            )
            receipt.set_items(items)
            
            db.session.add(receipt)
            db.session.commit()

            flash('Receipt uploaded successfully!', 'success')
            # If submitted via fetch (AJAX), return JSON so JS can redirect
            if request.headers.get('X-Requested-With') == 'fetch':
                return jsonify({'success': True, 'redirect': url_for('manager_transactions')})
            return redirect(url_for('manager_transactions'))

        except Exception as e:
            flash(f'Error uploading receipt: {str(e)}', 'danger')
    
    # Get products with stock - format for template
    inventories = Inventory.query.filter_by(center_id=user.center_id).all()
    
    # Format inventory items with product information
    inventory_items = []
    for inv in inventories:
        if inv.quantity > 0:
            inventory_items.append({
                'id': inv.product_id,
                'product_name': inv.product.name,
                'quantity': inv.quantity,
                'unit_price': inv.product.price,  # Use actual product price
                'category': ''  # Product model doesn't have category
            })
    
    return render_template('manager/upload_receipt.html', inventory_items=inventory_items)

@app.route('/manager/transactions')
@manager_required
def manager_transactions():
    user = User.query.get(session['user_id'])
    receipts = Receipt.query.filter_by(center_id=user.center_id).order_by(Receipt.created_at.desc()).all()
    withdrawals = Withdrawal.query.filter_by(center_id=user.center_id).order_by(Withdrawal.created_at.desc()).all()
    return render_template('manager/transactions.html', receipts=receipts, withdrawals=withdrawals)

@app.route('/manager/receipts/<int:receipt_id>')
@manager_required
def manager_receipt_detail(receipt_id):
    user = User.query.get(session['user_id'])
    receipt = Receipt.query.get_or_404(receipt_id)
    
    # Security check: Ensure manager can only view their own center's receipts
    if receipt.center_id != user.center_id:
        flash('Access denied. You can only view receipts from your own center.', 'danger')
        return redirect(url_for('manager_transactions'))
    
    # Parse the items JSON to get product details
    items = receipt.get_items()
    
    # Enrich items with product names
    enriched_items = []
    for item in items:
        product = Product.query.get(item.get('product_id'))
        enriched_items.append({
            'product_name': product.name if product else 'Unknown Product',
            'quantity': item.get('quantity', 0),
            'unit_price': item.get('unit_price', 0.0),
            'subtotal': item.get('quantity', 0) * item.get('unit_price', 0.0)
        })
    
    # Check if price was overridden
    price_overridden = abs(receipt.calculated_total - receipt.final_total) > 0.01
    
    return render_template('manager/receipt_detail.html',
                         receipt=receipt,
                         items=enriched_items,
                         price_overridden=price_overridden)

@app.route('/manager/receipts/<int:receipt_id>/delete', methods=['POST'])
@manager_required
def manager_receipt_delete(receipt_id):
    user = User.query.get(session['user_id'])
    try:
        result = delete_receipt(receipt_id, user.center_id)
        return jsonify(result)
    except StockError as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/manager/reports')
@manager_required
def manager_reports():
    user = User.query.get(session['user_id'])
    center = user.center
    
    # Stock analytics
    products = Product.query.all()
    analytics = []
    for product in products:
        stats = get_stock_analytics(center.id, product.id)
        if stats['allocated'] > 0:  # Only show products with allocation
            analytics.append({
                'product': product,
                'current': stats['current'],
                'dispatched': stats['dispatched'],
                'allocated': stats['allocated']
            })
    
    # Receipt statistics
    total_receipts = Receipt.query.filter_by(center_id=center.id).count()
    approved_receipts = Receipt.query.filter_by(center_id=center.id, status='approved').count()
    
    # Financial summary
    # Total revenue = sum of all approved receipts final_total
    approved_receipt_list = Receipt.query.filter_by(center_id=center.id, status='approved').all()
    total_revenue = sum(r.final_total for r in approved_receipt_list)
    
    # Total withdrawn for this center
    center_withdrawals = Withdrawal.query.filter_by(center_id=center.id).all()
    total_withdrawn = sum(w.amount for w in center_withdrawals)
    
    return render_template('manager/reports.html', 
                         center=center, 
                         analytics=analytics,
                         total_receipts=total_receipts,
                         approved_receipts=approved_receipts,
                         total_revenue=total_revenue,
                         total_withdrawn=total_withdrawn)

@app.route('/manager/settings')
@manager_required
def manager_settings():
    user = User.query.get(session['user_id'])
    return render_template('manager/settings.html', user=user)

# ============= SETUP ROUTE (For Initial Database Setup) =============

@app.route('/setup-database-initial')
def setup_database():
    """
    One-time database setup route.
    Visit this URL after deployment to initialize the database.
    This route will be disabled after first use for security.
    """
    try:
        # Check if already initialized
        if User.query.first():
            return """
            <h1>✅ Database Already Initialized</h1>
            <p>The database has already been set up.</p>
            <p><a href="/">Go to Login</a></p>
            """
        
        # Initialize database
        init_db()
        
        return """
        <h1>✅ Database Initialized Successfully!</h1>
        <p>Your Emiral Pickup Hub database has been set up.</p>
        <h2>Default Login Credentials:</h2>
        <ul>
            <li><strong>Super Admin:</strong> username: <code>admin</code>, password: <code>admin123</code></li>
            <li><strong>Manager:</strong> username: <code>manager</code>, password: <code>manager123</code></li>
        </ul>
        <p><strong>⚠️ IMPORTANT:</strong> Change these passwords immediately after logging in!</p>
        <p><a href="/">Go to Login</a></p>
        """
    except Exception as e:
        return f"""
        <h1>❌ Database Initialization Failed</h1>
        <p>Error: {str(e)}</p>
        <p>Please check the logs in Render dashboard for more details.</p>
        """, 500

# ============= INITIALIZE DATABASE =============


def init_db():
    """Initialize database with sample data"""
    with app.app_context():
        db.create_all()
        
        # Check if already initialized
        if User.query.first():
            print("Database already initialized")
            return
        
        print("Initializing database...")
        
        # Create super admin
        admin = User(username='admin', role='super_admin', payment_confirmed=True)
        admin.set_password('admin123')
        db.session.add(admin)
        
        # Create owner (system owner who manages payments)
        owner = User(username='owner', role='owner', payment_confirmed=True)
        owner.set_password('owner123')
        db.session.add(owner)
        
        # Create sample products
        products_data = [
            {'name': 'Emiral Elixir', 'price': 25.00, 'description': 'Premium energy elixir', 'image_url': ''},
            {'name': 'Emiral Booster', 'price': 15.00, 'description': 'Quick energy boost', 'image_url': ''},
            {'name': 'Emiral Premium', 'price': 35.00, 'description': 'Luxury wellness blend', 'image_url': ''}
        ]
        
        for pd in products_data:
            product = Product(**pd)
            db.session.add(product)
        
        db.session.commit()
        
        # Create sample center
        center = Center(
            name='Lagos Hub',
            location='Victoria Island, Lagos',
            phone_number='+234 800 000 0000'
        )
        db.session.add(center)
        db.session.commit()
        
        # Create manager for the center (payment not confirmed by default)
        manager = User(username='manager', role='manager', center_id=center.id, payment_confirmed=False)
        manager.set_password('manager123')
        db.session.add(manager)
        db.session.commit()
        
        print("[OK] Database initialized!")
        print("  Admin: admin / admin123")
        print("  Manager: manager / manager123")

if __name__ == '__main__':
    try:
        init_db()
    except Exception as e:
        print(f"Warning: Database initialization failed. Some features may not work. Error: {e}")
    app.run(debug=True, host='0.0.0.0', port=5001)
