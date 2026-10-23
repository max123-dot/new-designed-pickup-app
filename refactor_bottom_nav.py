"""
refactor_bottom_nav.py
=====================
Replaces every <nav id="mobileBottomNav">…</nav> block in all HTML templates
with the canonical 4-tab bottom nav   Home | Receipts | Finances | More
and injects the More bottom-sheet HTML + scripts.

Run from the project root:
    python refactor_bottom_nav.py
"""

import os, re, glob

# ──────────────────────────────────────────────────────────────────────────────
# Canonical snippets
# ──────────────────────────────────────────────────────────────────────────────

# ── ADMIN portal (super_admin/) ───────────────────────────────────────────────
ADMIN_NAV = """\
    <!-- ── More Bottom Sheet Overlay ── -->
    <div id="moreSheetOverlay"></div>

    <!-- ── More Bottom Sheet ── -->
    <div id="moreBottomSheet" role="dialog" aria-modal="true" aria-label="More options">
        <div class="more-sheet-handle"></div>
        <div class="more-sheet-header">
            <span class="more-sheet-title">More</span>
            <button id="moreSheetClose" class="more-sheet-close" aria-label="Close">
                <span class="material-symbols-outlined" style="font-size:18px">close</span>
            </button>
        </div>
        <div class="more-sheet-items">
            <a href="{{ url_for('admin_centers') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint in ['admin_centers','admin_center_create','admin_center_edit','admin_center_analytics'] }}">
                <div class="item-icon" style="background:rgba(17,212,131,0.1);color:#11d483;">
                    <span class="material-symbols-outlined">store</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Centers</span>
                    <span class="item-sublabel">Manage franchise centers</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
            <a href="{{ url_for('admin_stock') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint in ['admin_stock','admin_center_analytics'] }}">
                <div class="item-icon" style="background:rgba(234,179,8,0.1);color:#eab308;">
                    <span class="material-symbols-outlined">inventory_2</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Stock</span>
                    <span class="item-sublabel">Allocate & monitor inventory</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
            <a href="{{ url_for('admin_users') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint in ['admin_users','admin_user_create'] }}">
                <div class="item-icon" style="background:rgba(99,102,241,0.1);color:#818cf8;">
                    <span class="material-symbols-outlined">group</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Users</span>
                    <span class="item-sublabel">Manage system users</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
            <a href="{{ url_for('admin_products') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint in ['admin_products','admin_product_create','admin_product_edit'] }}">
                <div class="item-icon" style="background:rgba(249,115,22,0.1);color:#fb923c;">
                    <span class="material-symbols-outlined">inventory</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Products</span>
                    <span class="item-sublabel">Product catalog</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
            <a href="{{ url_for('admin_payouts') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint in ['admin_payouts','admin_payout_edit'] }}">
                <div class="item-icon" style="background:rgba(16,185,129,0.1);color:#34d399;">
                    <span class="material-symbols-outlined">attach_money</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Product Payouts</span>
                    <span class="item-sublabel">Payout configuration</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
            <a href="{{ url_for('admin_withdrawals') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint == 'admin_withdrawals' }}">
                <div class="item-icon" style="background:rgba(239,68,68,0.1);color:#f87171;">
                    <span class="material-symbols-outlined">account_balance</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Withdrawals</span>
                    <span class="item-sublabel">Center withdrawal records</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
        </div>
    </div>

    <!-- ── Bottom Navigation Bar ── -->
    <nav id="mobileBottomNav">
        <a href="{{ url_for('admin_dashboard') }}"
            class="bottom-nav-item {{ 'active' if request.endpoint == 'admin_dashboard' }}">
            <span class="material-symbols-outlined">home</span>
            <span>Home</span>
        </a>
        <a href="{{ url_for('admin_receipts') }}"
            class="bottom-nav-item {{ 'active' if request.endpoint in ['admin_receipts','admin_receipt_detail'] }}">
            <span class="material-symbols-outlined">receipt</span>
            <span>Receipts</span>
        </a>
        <a href="{{ url_for('admin_finances') }}"
            class="bottom-nav-item {{ 'active' if request.endpoint == 'admin_finances' }}">
            <span class="material-symbols-outlined">payments</span>
            <span>Finances</span>
        </a>
        <button id="moreNavBtn" type="button"
            class="bottom-nav-item {{ 'more-active' if request.endpoint in ['admin_centers','admin_center_create','admin_center_edit','admin_center_analytics','admin_stock','admin_users','admin_user_create','admin_products','admin_product_create','admin_product_edit','admin_payouts','admin_payout_edit','admin_withdrawals'] }}"
            aria-haspopup="dialog">
            <span class="material-symbols-outlined">more_horiz</span>
            <span>More</span>
        </button>
    </nav>
    <script src="{{ url_for('static', filename='js/more-menu.js') }}"></script>"""

# ── MANAGER portal (manager/) ─────────────────────────────────────────────────
MANAGER_NAV = """\
    <!-- ── More Bottom Sheet Overlay ── -->
    <div id="moreSheetOverlay"></div>

    <!-- ── More Bottom Sheet ── -->
    <div id="moreBottomSheet" role="dialog" aria-modal="true" aria-label="More options">
        <div class="more-sheet-handle"></div>
        <div class="more-sheet-header">
            <span class="more-sheet-title">More</span>
            <button id="moreSheetClose" class="more-sheet-close" aria-label="Close">
                <span class="material-symbols-outlined" style="font-size:18px">close</span>
            </button>
        </div>
        <div class="more-sheet-items">
            <a href="{{ url_for('manager_inventory') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint == 'manager_inventory' }}">
                <div class="item-icon" style="background:rgba(234,179,8,0.1);color:#eab308;">
                    <span class="material-symbols-outlined">inventory_2</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Inventory</span>
                    <span class="item-sublabel">View your stock levels</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
            <a href="{{ url_for('manager_upload_receipt') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint == 'manager_upload_receipt' }}">
                <div class="item-icon" style="background:rgba(17,212,131,0.1);color:#11d483;">
                    <span class="material-symbols-outlined">upload_file</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Upload Receipt</span>
                    <span class="item-sublabel">Submit a new pickup receipt</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
            <a href="{{ url_for('manager_reports') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint == 'manager_reports' }}">
                <div class="item-icon" style="background:rgba(99,102,241,0.1);color:#818cf8;">
                    <span class="material-symbols-outlined">bar_chart</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Reports</span>
                    <span class="item-sublabel">Analytics & performance</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
            <a href="{{ url_for('manager_settings') }}"
                class="more-sheet-item {{ 'active-item' if request.endpoint == 'manager_settings' }}">
                <div class="item-icon" style="background:rgba(148,163,184,0.1);color:#94a3b8;">
                    <span class="material-symbols-outlined">settings</span>
                </div>
                <div class="item-text">
                    <span class="item-label">Settings</span>
                    <span class="item-sublabel">Account & preferences</span>
                </div>
                <span class="material-symbols-outlined" style="font-size:18px;color:#334d3e;">chevron_right</span>
            </a>
        </div>
    </div>

    <!-- ── Bottom Navigation Bar ── -->
    <nav id="mobileBottomNav">
        <a href="{{ url_for('manager_dashboard') }}"
            class="bottom-nav-item {{ 'active' if request.endpoint == 'manager_dashboard' }}">
            <span class="material-symbols-outlined">home</span>
            <span>Home</span>
        </a>
        <a href="{{ url_for('manager_transactions') }}"
            class="bottom-nav-item {{ 'active' if request.endpoint in ['manager_transactions','manager_receipt_detail'] }}">
            <span class="material-symbols-outlined">receipt</span>
            <span>Receipts</span>
        </a>
        <a href="{{ url_for('manager_reports') }}"
            class="bottom-nav-item {{ 'active' if request.endpoint == 'manager_reports' }}">
            <span class="material-symbols-outlined">bar_chart</span>
            <span>Finances</span>
        </a>
        <button id="moreNavBtn" type="button"
            class="bottom-nav-item {{ 'more-active' if request.endpoint in ['manager_inventory','manager_upload_receipt','manager_reports','manager_settings'] }}"
            aria-haspopup="dialog">
            <span class="material-symbols-outlined">more_horiz</span>
            <span>More</span>
        </button>
    </nav>
    <script src="{{ url_for('static', filename='js/more-menu.js') }}"></script>"""


# ──────────────────────────────────────────────────────────────────────────────
# The script also needs to remove the old script tag for more-menu if it was
# accidentally doubled, and remove bare duplicate sidebar-toggle script tags
# after the nav.
# ──────────────────────────────────────────────────────────────────────────────

NAV_PATTERN = re.compile(
    r'(\s*<!-- Mobile Bottom Navigation -->\s*)?'
    r'<nav\s+id=["\']mobileBottomNav["\'][^>]*>.*?</nav>'
    r'(\s*<script[^>]*more-menu\.js[^>]*></script>)?',
    re.DOTALL
)

def process_file(path, nav_snippet, portal):
    with open(path, encoding='utf-8') as f:
        content = f.read()

    if 'mobileBottomNav' not in content:
        print(f"  SKIP (no nav): {os.path.basename(path)}")
        return

    # Replace the old nav block (with optional comment header) with the new snippet
    new_content, count = NAV_PATTERN.subn(nav_snippet, content)

    if count == 0:
        # Try a more relaxed match
        simple = re.compile(r'<nav\s+id=["\']mobileBottomNav["\'][^>]*>.*?</nav>', re.DOTALL)
        new_content, count = simple.subn(nav_snippet, content)

    if count == 0:
        print(f"  WARN (pattern not matched): {os.path.basename(path)}")
        return

    # Remove any stray "<!-- Mobile Bottom Navigation -->" comments left behind
    new_content = re.sub(r'\s*<!-- Mobile Bottom Navigation -->\s*', '\n', new_content)

    # Remove duplicate more-menu.js script tags (keep only one)
    more_menu_re = re.compile(r'\s*<script\s+src=["\'][^"\']*more-menu\.js[^"\']*["\']>\s*</script>')
    scripts = more_menu_re.findall(new_content)
    if len(scripts) > 1:
        # Remove all but the last
        for _ in range(len(scripts) - 1):
            new_content = more_menu_re.sub('', new_content, count=1)

    with open(path, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print(f"  OK [{count} replacement(s)]: {os.path.relpath(path)}")


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    templates = os.path.join(base, 'templates')

    admin_dir   = os.path.join(templates, 'super_admin')
    manager_dir = os.path.join(templates, 'manager')

    admin_files   = sorted(glob.glob(os.path.join(admin_dir,   '*.html')))
    manager_files = sorted(glob.glob(os.path.join(manager_dir, '*.html')))

    print(f"\n=== Admin portal ({len(admin_files)} files) ===")
    for p in admin_files:
        process_file(p, ADMIN_NAV, 'admin')

    print(f"\n=== Manager portal ({len(manager_files)} files) ===")
    for p in manager_files:
        process_file(p, MANAGER_NAV, 'manager')

    print("\n✅ Done!")


if __name__ == '__main__':
    main()
