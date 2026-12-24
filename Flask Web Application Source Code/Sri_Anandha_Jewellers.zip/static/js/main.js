// Sri Anandha Jewellers - Frontend JavaScript

document.addEventListener('DOMContentLoaded', function() {
    initCartButtons();
    initWishlistButtons();
    initSearch();
    updateCounts();
});

function initCartButtons() {
    const buttons = document.querySelectorAll('.product-card .btn-add');
    buttons.forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            const card = this.closest('.product-card');
            const productId = parseInt(card.dataset.id);
            addToCart(productId);
        });
    });
}

function initWishlistButtons() {
    const buttons = document.querySelectorAll('.btn-wish');
    buttons.forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            const card = this.closest('.product-card');
            const productId = parseInt(card.dataset.id);
            toggleWishlist(productId, this);
        });
    });
}

function addToCart(productId) {
    fetch('/api/cart/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product_id: productId })
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            updateCounts();
            showToast('Item added to cart');
        }
    });
}

function removeFromCart(productId) {
    fetch('/api/cart/remove', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product_id: productId })
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            updateCounts();
            loadCartPage();
        }
    });
}

function toggleWishlist(productId, button) {
    fetch('/api/wishlist/toggle', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product_id: productId })
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            updateCounts();
            if (data.in_wishlist) {
                button.classList.add('active');
                button.textContent = '♥ In Wishlist';
            } else {
                button.classList.remove('active');
                button.textContent = '♡ Add to Wishlist';
            }
        }
    });
}

function updateCounts() {
    fetch('/api/cart/count')
        .then(r => r.json())
        .then(data => {
            const el = document.getElementById('cart-count-badge');
            if (el) el.textContent = data.count;
        });
    fetch('/api/wishlist/count')
        .then(r => r.json())
        .then(data => {
            const el = document.getElementById('wishlist-count-badge');
            if (el) el.textContent = data.count;
        });
}

function initSearch() {
    const searchInput = document.querySelector('.search-box input');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            const query = this.value.toLowerCase();
            const cards = document.querySelectorAll('.product-card');
            cards.forEach(card => {
                const title = card.querySelector('h3').textContent.toLowerCase();
                const desc = card.querySelector('p').textContent.toLowerCase();
                if (title.includes(query) || desc.includes(query)) {
                    card.style.display = 'flex';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    }
}

function loadCartPage() {
    // Reload cart page to reflect changes
    if (window.location.pathname === '/cart') {
        window.location.reload();
    }
}

function showToast(message) {
    const toast = document.createElement('div');
    toast.style.cssText = `
        position: fixed;
        bottom: 2rem;
        left: 50%;
        transform: translateX(-50%);
        background: var(--maroon, #8B0000);
        color: var(--gold, #FFD700);
        padding: 0.8rem 1.5rem;
        border-radius: 6px;
        font-weight: bold;
        z-index: 9999;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        border: 2px solid var(--dark-gold, #B8860B);
    `;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 2500);
}

// Cart page quantity update
document.addEventListener('DOMContentLoaded', function() {
    const qtySelects = document.querySelectorAll('.cart-item-qty select');
    qtySelects.forEach(select => {
        select.addEventListener('change', function() {
            // Quantity changes handled via page reload on next visit
            // For full AJAX, would need update endpoint
        });
    });

    const removeButtons = document.querySelectorAll('.remove-btn');
    removeButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            const item = this.closest('.cart-item');
            const productId = parseInt(item.dataset.id);
            removeFromCart(productId);
            item.remove();
        });
    });
});