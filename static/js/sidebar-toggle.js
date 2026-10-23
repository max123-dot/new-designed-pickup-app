/**
 * Sidebar Toggle Functionality - Responsive
 * Handles mobile sidebar toggle with overlay
 */

document.addEventListener('DOMContentLoaded', function () {
    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const mainContent = document.getElementById('mainContent');
    const overlay = document.getElementById('sidebarOverlay');

    if (!sidebar || !sidebarToggle) {
        console.log('Sidebar elements not found');
        return;
    }

    console.log('Sidebar toggle initialized');

    /**
     * Toggle sidebar visibility
     */
    function toggleSidebar() {
        console.log('Toggle clicked');

        // Check screen width
        const isMobile = window.innerWidth <= 1024;

        if (isMobile) {
            // Mobile toggle logic
            sidebar.classList.toggle('sidebar-open');
            if (overlay) {
                overlay.classList.toggle('overlay-open');
            }
        } else {
            // Desktop toggle logic (Collapsing)
            console.log('Toggling desktop collapse');
            sidebar.classList.toggle('sidebar-collapsed');
            if (mainContent) {
                mainContent.classList.toggle('main-expanded');
            }
        }

        // Update button icon
        const icon = sidebarToggle.querySelector('.material-symbols-outlined');
        if (icon) {
            const isOpen = isMobile ? sidebar.classList.contains('sidebar-open') : !sidebar.classList.contains('sidebar-collapsed');
            icon.textContent = isOpen ? 'close' : 'menu';
        }
    }

    // Toggle button click
    sidebarToggle.addEventListener('click', toggleSidebar);

    // Close on overlay click (mobile)
    if (overlay) {
        overlay.addEventListener('click', function () {
            if (sidebar.classList.contains('sidebar-open')) {
                toggleSidebar();
            }
        });
    }

    // Close sidebar on escape key
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
            if (sidebar.classList.contains('sidebar-open')) {
                toggleSidebar();
            }
        }
    });

    // Handle resize
    window.addEventListener('resize', function () {
        if (window.innerWidth > 1024) {
            // Reset mobile open state
            sidebar.classList.remove('sidebar-open');
            if (overlay) overlay.classList.remove('overlay-open');

            // Keep desktop state as is (unless we want to auto-expand?)
            // For now, let's reset to default (visible) to avoid confusion
            sidebar.classList.remove('sidebar-collapsed');
            if (mainContent) mainContent.classList.remove('main-expanded');

            const icon = sidebarToggle.querySelector('.material-symbols-outlined');
            if (icon) icon.textContent = 'menu';
        }
    });
});
