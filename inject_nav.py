
import os
import re

def inject_mobile_nav():
    templates_dir = r'c:\Users\user\OneDrive\Documents\new designed pickup app\templates'
    
    admin_nav = """
    <!-- Mobile Bottom Navigation -->
    <nav id="mobileBottomNav" class="lg:hidden">
        <a href="{{ url_for('admin_dashboard') }}" class="bottom-nav-item {{ 'active' if request.endpoint == 'admin_dashboard' }}">
            <span class="material-symbols-outlined">dashboard</span>
            <span>Home</span>
        </a>
        <a href="{{ url_for('admin_centers') }}" class="bottom-nav-item {{ 'active' if request.endpoint == 'admin_centers' }}">
            <span class="material-symbols-outlined">store</span>
            <span>Centers</span>
        </a>
        <a href="{{ url_for('admin_stock') }}" class="bottom-nav-item {{ 'active' if request.endpoint == 'admin_stock' }}">
            <span class="material-symbols-outlined">inventory_2</span>
            <span>Stock</span>
        </a>
        <a href="{{ url_for('admin_receipts') }}" class="bottom-nav-item {{ 'active' if request.endpoint == 'admin_receipts' }}">
            <span class="material-symbols-outlined">receipt</span>
            <span>Receipts</span>
        </a>
        <a href="{{ url_for('admin_finances') }}" class="bottom-nav-item {{ 'active' if request.endpoint == 'admin_finances' }}">
            <span class="material-symbols-outlined">payments</span>
            <span>Finances</span>
        </a>
    </nav>
    """

    manager_nav = """
    <!-- Mobile Bottom Navigation -->
    <nav id="mobileBottomNav" class="lg:hidden">
        <a href="{{ url_for('manager_dashboard') }}" class="bottom-nav-item {{ 'active' if request.endpoint == 'manager_dashboard' }}">
            <span class="material-symbols-outlined">dashboard</span>
            <span>Home</span>
        </a>
        <a href="{{ url_for('manager_inventory') }}" class="bottom-nav-item {{ 'active' if request.endpoint == 'manager_inventory' }}">
            <span class="material-symbols-outlined">inventory_2</span>
            <span>Inventory</span>
        </a>
        <a href="{{ url_for('manager_upload_receipt') }}" class="bottom-nav-item {{ 'active' if request.endpoint == 'manager_upload_receipt' }}">
            <span class="material-symbols-outlined">upload_file</span>
            <span>Upload</span>
        </a>
        <a href="{{ url_for('manager_transactions') }}" class="bottom-nav-item {{ 'active' if request.endpoint == 'manager_transactions' }}">
            <span class="material-symbols-outlined">receipt_long</span>
            <span>Transactions</span>
        </a>
    </nav>
    """

    css_link = '<link rel="stylesheet" href="{{ url_for(\'static\', filename=\'css/mobile-nav.css\') }}">'

    for root, dirs, files in os.walk(templates_dir):
        for file in files:
            if file.endswith('.html'):
                path = os.path.join(root, file)
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Avoid duplicate injection
                if 'mobile-nav.css' in content:
                    continue

                # Inject CSS link in head
                if '</head>' in content:
                    content = content.replace('</head>', f'    {css_link}\n</head>')

                # Inject Nav before </body>
                if 'super_admin' in path:
                    content = content.replace('</body>', f'{admin_nav}\n</body>')
                elif 'manager' in path:
                    content = content.replace('</body>', f'{manager_nav}\n</body>')
                
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"Injected into {path}")

if __name__ == "__main__":
    inject_mobile_nav()
