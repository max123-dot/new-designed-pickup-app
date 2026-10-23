/**
 * Emiral Hub - User Onboarding Tour
 * Provides guided tours for new Super Admin and Manager users
 */

(function() {
    'use strict';

    // Tour configuration for Super Admin
    const superAdminSteps = [
        {
            element: document.querySelector('aside nav'),
            title: 'Navigation Menu',
            intro: 'This is your main navigation. Access all admin features from here including Centers, Stock, Receipts, and more.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="admin_centers"]'),
            title: 'Manage Centers',
            intro: 'Create and manage franchise centers. Each center can have managers assigned and stock allocated.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="admin_stock"]'),
            title: 'Stock Allocation',
            intro: 'Allocate products to centers from here. Track inventory levels and manage stock distribution.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="admin_receipts"]'),
            title: 'Receipt Review',
            intro: 'Review and approve receipts submitted by managers. This is where you verify sales and authorize payouts.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="admin_finances"]'),
            title: 'Financial Overview',
            intro: 'View center balances and process withdrawals. Track all financial transactions here.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="admin_users"]'),
            title: 'User Management',
            intro: 'Create and manage user accounts. Assign managers to centers and control access.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="admin_products"]'),
            title: 'Product Catalog',
            intro: 'Manage your product catalog. Add new products, set prices, and update descriptions.',
            position: 'right'
        },
        {
            element: document.querySelector('.grid.grid-cols-1.md\\:grid-cols-4'),
            title: 'Dashboard Overview',
            intro: 'Your quick stats are displayed here. Monitor total centers, balances, pending receipts, and recent activity at a glance.',
            position: 'bottom'
        }
    ];

    // Tour configuration for Manager
    const managerSteps = [
        {
            element: document.querySelector('aside nav'),
            title: 'Navigation Menu',
            intro: 'This is your main navigation. Access all your features from here.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="manager_inventory"]'),
            title: 'View Inventory',
            intro: 'Check your allocated stock here. See what products you have available for sale.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="manager_upload_receipt"]'),
            title: 'Upload Receipts',
            intro: 'Submit sales receipts here. Select products sold, enter customer details, and upload proof of sale.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="manager_transactions"]'),
            title: 'Transaction History',
            intro: 'View all your submitted receipts and their approval status. Track your sales history.',
            position: 'right'
        },
        {
            element: document.querySelector('a[href*="manager_reports"]'),
            title: 'Reports & Analytics',
            intro: 'Access detailed reports on your sales performance, stock analytics, and financial summary.',
            position: 'right'
        },
        {
            element: document.querySelector('.mb-8 h2'),
            title: 'Stock Analytics',
            intro: 'Track your stock metrics: Total Allocated (from admin), Total Dispatched (sold items), and Current Stock (available for sale).',
            position: 'bottom'
        },
        {
            element: document.querySelector('.grid.grid-cols-1.md\\:grid-cols-4'),
            title: 'Quick Stats',
            intro: 'Monitor your current balance, pending receipts, inventory count, and low stock alerts at a glance.',
            position: 'bottom'
        }
    ];

    // Check if user needs to see the tour
    function shouldShowTour() {
        const tourFlag = document.getElementById('show-tour-flag');
        return tourFlag && tourFlag.value === 'true';
    }

    // Get user role
    function getUserRole() {
        const roleFlag = document.getElementById('user-role-flag');
        return roleFlag ? roleFlag.value : null;
    }

    // Mark tour as completed via API
    async function completeTour() {
        try {
            const response = await fetch('/api/complete-tour', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            const data = await response.json();
            if (!data.success) {
                console.error('Failed to mark tour as completed:', data.error);
            }
        } catch (error) {
            console.error('Error completing tour:', error);
        }
    }

    // Filter out steps with null elements
    function filterValidSteps(steps) {
        return steps.filter(step => step.element !== null);
    }

    // Show welcome modal with tour options
    function showWelcomeModal(role) {
        const modal = document.createElement('div');
        modal.className = 'introjs-welcome-modal';
        modal.id = 'welcome-tour-modal';
        
        const roleName = role === 'super_admin' ? 'Super Admin' : 'Manager';
        
        modal.innerHTML = `
            <div class="introjs-welcome-content">
                <div class="introjs-welcome-icon">🎉</div>
                <h2 class="introjs-welcome-title">Welcome to Emiral Hub!</h2>
                <p class="introjs-welcome-text">
                    Hi there, ${roleName}! We're excited to have you on board. 
                    Would you like a quick tour of the platform? It only takes a minute!
                </p>
                <div class="introjs-welcome-buttons">
                    <button class="introjs-welcome-skip" id="skip-tour-btn">Skip for now</button>
                    <button class="introjs-welcome-start" id="start-tour-btn">Start Tour</button>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        
        // Handle skip button
        document.getElementById('skip-tour-btn').addEventListener('click', function() {
            modal.remove();
            completeTour();
        });
        
        // Handle start button
        document.getElementById('start-tour-btn').addEventListener('click', function() {
            modal.remove();
            startTour(role);
        });
    }

    // Start the tour
    function startTour(role) {
        const steps = role === 'super_admin' ? superAdminSteps : managerSteps;
        const validSteps = filterValidSteps(steps);
        
        if (validSteps.length === 0) {
            console.warn('No valid tour steps found');
            completeTour();
            return;
        }

        // Check if introJs is available
        if (typeof introJs === 'undefined') {
            console.error('Intro.js library not loaded');
            completeTour();
            return;
        }

        const intro = introJs();
        
        intro.setOptions({
            steps: validSteps,
            showProgress: true,
            showBullets: true,
            exitOnOverlayClick: false,
            showStepNumbers: true,
            keyboardNavigation: true,
            disableInteraction: false,
            scrollToElement: true,
            scrollPadding: 30,
            nextLabel: 'Next →',
            prevLabel: '← Back',
            skipLabel: 'Skip Tour',
            doneLabel: 'Finish! 🎉',
            hidePrev: true,
            tooltipClass: 'emiral-tooltip',
            highlightClass: 'emiral-highlight'
        });

        intro.oncomplete(function() {
            completeTour();
        });

        intro.onexit(function() {
            completeTour();
        });

        intro.start();
    }

    // Initialize tour when DOM is ready
    function initTour() {
        if (!shouldShowTour()) {
            return;
        }

        const role = getUserRole();
        if (!role) {
            console.warn('User role not found');
            return;
        }

        // Small delay to ensure page is fully rendered
        setTimeout(function() {
            showWelcomeModal(role);
        }, 500);
    }

    // Run when DOM is loaded
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initTour);
    } else {
        initTour();
    }
})();
