import os
from datetime import datetime, timedelta
import random

from app import app
from models import db, User, Center, Product, Inventory, Receipt, ProductPayout, Withdrawal

def reset_and_seed():
    with app.app_context():
        # Clean existing data to avoid conflicts for this quick test script, or we can just append
        # Let's just create test users if they don't exist

        # Create Centers
        centers_data = [
            {"name": "Downtown Lagos Hub", "location": "123 Marina Rd, Lagos", "phone_number": "+2348012345678"},
            {"name": "Abuja Central Pickup", "location": "45 Wuse Zone, Abuja", "phone_number": "+2348087654321"}
        ]
        
        centers = []
        for cdata in centers_data:
            center = Center.query.filter_by(name=cdata['name']).first()
            if not center:
                center = Center(**cdata)
                db.session.add(center)
            centers.append(center)
        db.session.commit()

        # Create Products
        products_data = [
            {"name": "Standard Delivery Box", "price": 1500.00, "description": "Standard 5kg box"},
            {"name": "Express Envelope", "price": 500.00, "description": "A4 express document envelope"},
            {"name": "Fragile Cargo Crate", "price": 5000.00, "description": "Wooden crate for fragile goods"}
        ]
        
        products = []
        for pdata in products_data:
            product = Product.query.filter_by(name=pdata['name']).first()
            if not product:
                product = Product(**pdata)
                db.session.add(product)
            products.append(product)
        db.session.commit()

        # Allocate Inventory & Payouts
        for center in centers:
            for product in products:
                # Inventory
                inv = Inventory.query.filter_by(center_id=center.id, product_id=product.id).first()
                if not inv:
                    inv = Inventory(center_id=center.id, product_id=product.id, quantity=random.randint(50, 200))
                    db.session.add(inv)
                else:
                    inv.quantity = random.randint(50, 200)

                # Payouts
                payout = ProductPayout.query.filter_by(center_id=center.id, product_id=product.id).first()
                if not payout:
                    payout = ProductPayout(center_id=center.id, product_id=product.id, payout_per_unit=product.price * 0.1) # 10% commission
                    db.session.add(payout)

        db.session.commit()

        # Create Users
        admin_username = "admin@gmail.com"
        manager_username = "test_manager"

        admin_user = User.query.filter_by(username=admin_username).first()
        if not admin_user:
            admin_user = User(username=admin_username, role="super_admin", payment_confirmed=True, is_first_login=False)
            admin_user.set_password("admin123")
            db.session.add(admin_user)
        else:
            admin_user.payment_confirmed = True

        manager_user = User.query.filter_by(username=manager_username).first()
        if not manager_user:
            manager_user = User(username=manager_username, role="manager", center_id=centers[0].id, payment_confirmed=True, is_first_login=False)
            manager_user.set_password("manager123")
            db.session.add(manager_user)
        else:
            manager_user.payment_confirmed = True

        db.session.commit()

        # Create Receipts (Dummy Data)
        statuses = ['pending', 'approved', 'rejected']
        customers = ["John Doe", "Jane Smith", "Aliyu Musa", "Chinedu Okoro", "Sarah Connor"]
        
        for _ in range(10): # Let's create 10 dummy receipts
            center = random.choice(centers)
            status = random.choice(statuses)
            
            # Select 1-3 random products to include
            receipt_products = random.sample(products, random.randint(1, 3))
            
            receipt = Receipt(
                center_id=center.id,
                status=status,
                customer_name=random.choice(customers),
                customer_phone=f"080{random.randint(1000000, 9999999)}",
                transaction_date=datetime.utcnow() - timedelta(days=random.randint(0, 14)),
                created_at=datetime.utcnow() - timedelta(days=random.randint(0, 5), hours=random.randint(0, 23)),
                items_json="[]"
            )
            db.session.add(receipt)
            db.session.flush() # Get receipt ID
            
            total_calc = 0
            items_list = []
            for prod in receipt_products:
                qty = random.randint(1, 5)
                sub = qty * prod.price
                total_calc += sub
                
                items_list.append({
                    "product_id": prod.id,
                    "product_name": prod.name,
                    "quantity": qty,
                    "unit_price": prod.price,
                })
                
            import json
            receipt.items_json = json.dumps(items_list)
            receipt.calculated_total = total_calc
            receipt.final_total = total_calc # Or override randomly maybe
            
        db.session.commit()
        
        # Withdrawals (Dummy Data)
        for center in centers:
            for _ in range(random.randint(0, 2)):
                w = Withdrawal(
                    center_id=center.id,
                    amount=random.uniform(500, 5000),
                    withdrawn_by=admin_user.id,
                    created_at=datetime.utcnow() - timedelta(days=random.randint(1, 30))
                )
                db.session.add(w)
                
        db.session.commit()

        print(f"Test Super Admin Credentials:")
        print(f"Username: {admin_username}")
        print(f"Password: admin123")
        print(f"Role: Super Admin (Payment Confirmed: {admin_user.payment_confirmed})")
        print()
        print(f"Test Manager Credentials:")
        print(f"Username: {manager_username}")
        print(f"Password: manager123")
        print(f"Role: Manager for {centers[0].name} (Payment Confirmed: {manager_user.payment_confirmed})")
        print()
        print("Successfully seeded dummy data (Centers, Products, Inventory, Payouts, Receipts, Withdrawals).")

if __name__ == '__main__':
    reset_and_seed()
