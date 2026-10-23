/* ============================================================
   EMIRAL HUB — More Tab Bottom Sheet Overflow Menu
   Works for both Admin (super_admin) and Manager portals.
   ============================================================ */

(function () {
    'use strict';

    function init() {
        const moreBtn = document.getElementById('moreNavBtn');
        const sheet = document.getElementById('moreBottomSheet');
        const overlay = document.getElementById('moreSheetOverlay');
        const closeBtn = document.getElementById('moreSheetClose');

        if (!moreBtn || !sheet || !overlay) return;

        function openSheet() {
            sheet.classList.add('open');
            overlay.classList.add('open');
            document.body.style.overflow = 'hidden';
        }

        function closeSheet() {
            sheet.classList.remove('open');
            overlay.classList.remove('open');
            document.body.style.overflow = '';
        }

        moreBtn.addEventListener('click', function (e) {
            e.preventDefault();
            if (sheet.classList.contains('open')) {
                closeSheet();
            } else {
                openSheet();
            }
        });

        overlay.addEventListener('click', closeSheet);

        if (closeBtn) {
            closeBtn.addEventListener('click', closeSheet);
        }

        // Close sheet when a menu item is tapped (navigation takes over)
        sheet.querySelectorAll('a').forEach(function (link) {
            link.addEventListener('click', closeSheet);
        });

        // Close on back-swipe / Escape key
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') closeSheet();
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
