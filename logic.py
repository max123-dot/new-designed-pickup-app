"""
Core Business Logic - NON-NEGOTIABLE RULES
This module implements the strict Hub & Spoke architecture.
"""
from models import db, Center, Product, Inventory, ProductPayout, Receipt, Withdrawal
from datetime import datetime
from sqlalchemy.exc import IntegrityError

class StockError(Exception):
    """Raised when stock operations violate business rules"""
    pass

class PayoutError(Exception):
    """Raised when payout operations fail"""
    pass

class DuplicateReceiptError(Exception):
    """Raised when a submitted receipt appears to be a duplicate"""
    pass

def find_receipt_by_image_hash(center_id, image_hash):
    """
    Return any pending/approved receipt in the same center whose image_hash matches.
    Scope is center-wide (no date window) because an identical image re-used at
    any point in time is always suspicious.

    Args:
        center_id  : int
        image_hash : str  – SHA-256 hex digest (64 chars)

    Returns:
        list of dicts [{id, status, created_at, source}]
    """
    if not image_hash:
        return []

    matches = Receipt.query.filter(
        Receipt.center_id == center_id,
        Receipt.image_hash == image_hash,
        Receipt.status.in_(['pending', 'approved'])
    ).all()

    return [
        {
            'id':         r.id,
            'status':     r.status,
            'created_at': r.created_at.strftime('%b %d, %Y at %I:%M %p'),
            'source':     'image'
        }
        for r in matches
    ]


def check_duplicate_receipt(center_id, customer_name, transaction_date, items,
                            lookback_days=30, image_hash=None):
    """
    Check whether a receipt looks like a duplicate of a recently-submitted one.

    Checks two independent signals and merges them:
      1. Metadata match – same center + customer name + date + product set (within lookback window)
      2. Image hash match – identical raw image bytes already on file for this center (no date limit)

    Each match entry includes a 'source' key: 'metadata' | 'image'.

    Args:
        center_id        : int
        customer_name    : str
        transaction_date : datetime.date
        items            : list of dicts [{product_id, quantity, unit_price}, ...]
        lookback_days    : int   – metadata look-back window in days (default 30)
        image_hash       : str | None – SHA-256 hex digest of receipt image bytes

    Returns:
        dict  { is_duplicate: bool, matches: [{id, status, created_at, source}] }
    """
    from datetime import timedelta

    all_matches = []

    # ── Signal 1: metadata match ──────────────────────────────────────────────
    if customer_name and transaction_date and items:
        def _normalise(item_list):
            return frozenset(
                (int(i['product_id']), int(i['quantity']))
                for i in item_list
            )

        incoming_sig = _normalise(items)
        name_lower   = customer_name.strip().lower()
        cutoff       = datetime.utcnow() - timedelta(days=lookback_days)

        candidates = Receipt.query.filter(
            Receipt.center_id == center_id,
            Receipt.customer_name.ilike(name_lower),
            Receipt.transaction_date == transaction_date,
            Receipt.status.in_(['pending', 'approved']),
            Receipt.created_at >= cutoff
        ).all()

        seen_ids = set()
        for r in candidates:
            try:
                r_sig = _normalise(r.get_items())
            except Exception:
                continue
            if r_sig == incoming_sig:
                seen_ids.add(r.id)
                all_matches.append({
                    'id':         r.id,
                    'status':     r.status,
                    'created_at': r.created_at.strftime('%b %d, %Y at %I:%M %p'),
                    'source':     'metadata'
                })

    # ── Signal 2: image hash match ────────────────────────────────────────────
    if image_hash:
        img_matches = find_receipt_by_image_hash(center_id, image_hash)
        for m in img_matches:
            # Avoid listing the same receipt twice if both signals fire
            if m['id'] not in {x['id'] for x in all_matches}:
                all_matches.append(m)

    return {
        'is_duplicate': len(all_matches) > 0,
        'matches':      all_matches
    }


def allocate_stock(center_id, product_id, quantity_to_add):
    """
    ADMIN ONLY - Add stock to a center
    This is THE ONLY way Allocated Stock increases
    
    Rules:
    - Increases Inventory.quantity (Current Stock)
    - Allocated = Current + Dispatched (calculated, never stored)
    """
    if quantity_to_add <= 0:
        raise StockError("Quantity must be positive")
    
    inventory = Inventory.query.filter_by(
        center_id=center_id,
        product_id=product_id
    ).first()
    
    if inventory:
        inventory.quantity += quantity_to_add
    else:
        inventory = Inventory(
            center_id=center_id,
            product_id=product_id,
            quantity=quantity_to_add
        )
        db.session.add(inventory)
    
    db.session.commit()
    return inventory

def deduct_stock(center_id, product_id, quantity_to_deduct):
    """
    ADMIN ONLY - Deduct stock from a center
    Used for corrections or manual stock adjustments
    
    Rules:
    - Decreases Inventory.quantity (Current Stock)
    - Cannot deduct more than available stock
    - Cannot deduct from non-existent inventory
    """
    if quantity_to_deduct <= 0:
        raise StockError("Quantity must be positive")
    
    inventory = Inventory.query.filter_by(
        center_id=center_id,
        product_id=product_id
    ).first()
    
    if not inventory:
        raise StockError("No inventory found for this product at this center")
    
    if inventory.quantity < quantity_to_deduct:
        raise StockError(
            f"Insufficient stock. Available: {inventory.quantity}, "
            f"Requested to deduct: {quantity_to_deduct}"
        )
    
    inventory.quantity -= quantity_to_deduct
    db.session.commit()
    return inventory

def get_stock_analytics(center_id, product_id):
    """
    Calculate stock metrics following the Golden Formula
    
    Returns:
        {
            'current': int,      # Live inventory
            'dispatched': int,   # Sold from approved receipts
            'allocated': int     # current + dispatched (NEVER edited manually)
        }
    """
    inventory = Inventory.query.filter_by(
        center_id=center_id,
        product_id=product_id
    ).first()
    
    current = inventory.quantity if inventory else 0
    
    # Calculate dispatched from approved receipts
    approved_receipts = Receipt.query.filter_by(
        center_id=center_id,
        status='approved'
    ).all()
    
    dispatched = 0
    for receipt in approved_receipts:
        items = receipt.get_items()
        for item in items:
            if item.get('product_id') == product_id:
                dispatched += item.get('quantity', 0)
    
    # GOLDEN FORMULA
    allocated = current + dispatched
    
    return {
        'current': current,
        'dispatched': dispatched,
        'allocated': allocated
    }

def approve_receipt(receipt_id, admin_user_id):
    """
    ADMIN ONLY - Approve a receipt (all-or-nothing)
    
    Process:
    1. Validate stock availability for ALL items
    2. Deduct stock from inventory
    3. Calculate payout based on ProductPayout rates
    4. Add payout to center balance
    5. Update receipt status
    
    CRITICAL: Receipt total does NOT affect balance.
              Only ProductPayout rates determine earnings.
    """
    receipt = Receipt.query.get(receipt_id)
    if not receipt:
        raise StockError("Receipt not found")
    
    if receipt.status != 'pending':
        raise StockError("Can only approve pending receipts")
    
    items = receipt.get_items()
    
    # PHASE 1: Validate ALL items have sufficient stock
    for item in items:
        product_id = item.get('product_id')
        quantity = item.get('quantity', 0)
        
        inventory = Inventory.query.filter_by(
            center_id=receipt.center_id,
            product_id=product_id
        ).first()
        
        current_stock = inventory.quantity if inventory else 0
        
        if current_stock < quantity:
            product = Product.query.get(product_id)
            product_name = product.name if product else f"Product ID {product_id}"
            raise StockError(
                f"Insufficient stock for {product_name}. "
                f"Available: {current_stock}, Required: {quantity}"
            )
    
    # PHASE 2: Deduct stock and calculate payout
    total_payout = 0.0
    
    for item in items:
        product_id = item.get('product_id')
        quantity = item.get('quantity', 0)
        
        # Deduct stock
        inventory = Inventory.query.filter_by(
            center_id=receipt.center_id,
            product_id=product_id
        ).first()
        
        inventory.quantity -= quantity
        
        # Calculate payout (NOT from receipt total!)
        payout_config = ProductPayout.query.filter_by(
            center_id=receipt.center_id,
            product_id=product_id
        ).first()
        
        payout_per_unit = payout_config.payout_per_unit if payout_config else 0.0
        total_payout += quantity * payout_per_unit
    
    # PHASE 3: Update center balance
    center = Center.query.get(receipt.center_id)
    center.current_balance += total_payout
    
    # PHASE 4: Update receipt status
    receipt.status = 'approved'
    receipt.reviewed_at = datetime.utcnow()
    receipt.reviewed_by = admin_user_id
    
    db.session.commit()
    
    return {
        'receipt_id': receipt_id,
        'payout_added': total_payout,
        'new_balance': center.current_balance
    }

def reject_receipt(receipt_id, admin_user_id):
    """
    ADMIN ONLY - Reject a receipt
    
    Rules:
    - NO stock changes
    - NO balance changes
    - Only status update
    """
    receipt = Receipt.query.get(receipt_id)
    if not receipt:
        raise StockError("Receipt not found")
    
    if receipt.status != 'pending':
        raise StockError("Can only reject pending receipts")
    
    receipt.status = 'rejected'
    receipt.reviewed_at = datetime.utcnow()
    receipt.reviewed_by = admin_user_id
    
    db.session.commit()
    
    return {'receipt_id': receipt_id, 'status': 'rejected'}

def withdraw_balance(center_id, admin_user_id):
    """
    ADMIN ONLY - Withdraw full balance
    
    Rules:
    - Always withdraws FULL balance
    - Instant operation
    - Resets balance to zero
    """
    center = Center.query.get(center_id)
    if not center:
        raise PayoutError("Center not found")
    
    if center.current_balance <= 0:
        raise PayoutError("No balance to withdraw")
    
    amount = center.current_balance
    
    # Record withdrawal
    withdrawal = Withdrawal(
        center_id=center_id,
        amount=amount,
        withdrawn_by=admin_user_id
    )
    db.session.add(withdrawal)
    
    # Reset balance
    center.current_balance = 0.0
    
    db.session.commit()
    
    return {
        'center_id': center_id,
        'amount_withdrawn': amount,
        'new_balance': 0.0
    }

def set_product_payout(center_id, product_id, payout_per_unit):
    """
    ADMIN ONLY - Set payout rate for a product at a center
    
    Rules:
    - One record per center+product combination
    - Affects future approvals only
    """
    if payout_per_unit < 0:
        raise PayoutError("Payout cannot be negative")
    
    payout = ProductPayout.query.filter_by(
        center_id=center_id,
        product_id=product_id
    ).first()
    
    if payout:
        payout.payout_per_unit = payout_per_unit
    else:
        payout = ProductPayout(
            center_id=center_id,
            product_id=product_id,
            payout_per_unit=payout_per_unit
        )
        db.session.add(payout)
    
    db.session.commit()
    return payout

def delete_receipt(receipt_id, center_id=None):
    """
    Delete a receipt if it is still pending.
    If center_id is provided, it must match the receipt's center_id.
    If center_id is None, it is an administrative deletion.
    """
    receipt = Receipt.query.get(receipt_id)
    if not receipt:
        raise StockError("Receipt not found")
    
    if center_id is not None and receipt.center_id != center_id:
        raise StockError("Access denied: Receipt does not belong to your center")
        
    if receipt.status != 'pending':
        raise StockError("Only pending receipts can be deleted")
    
    db.session.delete(receipt)
    db.session.commit()
    
    return {'success': True, 'message': 'Receipt deleted successfully'}
