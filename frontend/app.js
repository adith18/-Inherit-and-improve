const state = {
  token: localStorage.getItem('token') || '',
  products: [],
  cart: [],
  orders: [],
};

const els = {
  username: document.getElementById('username'),
  password: document.getElementById('password'),
  status: document.getElementById('status'),
  authBadge: document.getElementById('authBadge'),
  authState: document.getElementById('authState'),
  loginBtn: document.getElementById('loginBtn'),
  productList: document.getElementById('productList'),
  catalogCount: document.getElementById('catalogCount'),
  couponCode: document.getElementById('couponCode'),
  placeOrderBtn: document.getElementById('placeOrderBtn'),
  orderItems: document.getElementById('orderItems'),
  orderCount: document.getElementById('orderCount'),
  orderMessage: document.getElementById('orderMessage'),
  ordersList: document.getElementById('ordersList'),
  statsProducts: document.getElementById('statsProducts'),
  statsBasket: document.getElementById('statsBasket'),
  statsOrders: document.getElementById('statsOrders'),
  cartTotal: document.getElementById('cartTotal'),
  summaryTotal: document.getElementById('summaryTotal'),
  summaryOrders: document.getElementById('summaryOrders'),
};

function formatCurrency(value) {
  return `$${Number(value).toFixed(2)}`;
}

function setStatus(message) {
  els.status.textContent = message;
}

function updateAuthUI() {
  const signedIn = Boolean(state.token);
  els.authBadge.textContent = signedIn ? 'Signed in' : 'Guest';
  els.authState.textContent = signedIn ? 'Ready' : 'Guest';
  els.loginBtn.textContent = signedIn ? 'Refresh session' : 'Sign in';
}

function updateSummaryMetrics() {
  const basketTotal = state.cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
  els.statsProducts.textContent = state.products.length;
  els.statsBasket.textContent = formatCurrency(basketTotal);
  els.statsOrders.textContent = state.orders.length;
  els.cartTotal.textContent = formatCurrency(basketTotal);
  els.summaryTotal.textContent = formatCurrency(basketTotal);
  els.summaryOrders.textContent = state.orders.length;
  els.orderCount.textContent = `${state.cart.reduce((sum, item) => sum + item.quantity, 0)} items`;
  els.catalogCount.textContent = `${state.products.length} items`;
}

async function fetchJson(url, options = {}) {
  const headers = options.headers || {};
  if (state.token) headers.Authorization = `Token ${state.token}`;
  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  const response = await fetch(url, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || data.detail || 'Request failed');
  }
  return data;
}

async function loadProducts() {
  const products = await fetchJson('/api/products/');
  state.products = products;
  renderProducts();
}

async function loadOrders() {
  if (!state.token) {
    els.ordersList.innerHTML = '<div class="empty-state">Sign in to view your order history.</div>';
    return;
  }
  const orders = await fetchJson('/api/orders/');
  state.orders = orders;
  renderOrders();
}

function renderProducts() {
  updateSummaryMetrics();
  if (!state.products.length) {
    els.productList.innerHTML = '<div class="empty-state">No products are available right now.</div>';
    return;
  }

  els.productList.innerHTML = state.products
    .map((product) => {
      const stockState = product.stock < 3 ? 'Low stock' : 'In stock';
      return `
        <div class="product-item">
          <div class="product-meta">
            <strong>${product.name}</strong>
            <span>${stockState} · $${Number(product.price).toFixed(2)} · stock ${product.stock}</span>
          </div>
          <button class="add-btn" data-product-id="${product.id}">Add</button>
        </div>
      `;
    })
    .join('');
}

function renderCart() {
  updateSummaryMetrics();
  if (!state.cart.length) {
    els.orderItems.innerHTML = '<div class="empty-state">Your basket is empty. Add a product to begin.</div>';
    return;
  }

  els.orderItems.innerHTML = state.cart
    .map((item) => `
      <div class="order-item">
        <div>
          <strong>${item.name}</strong>
          <span>Qty ${item.quantity}</span>
        </div>
        <div class="quantity-controls">
          <button class="remove-btn" data-action="remove" data-product-id="${item.id}">×</button>
          <button data-action="decrease" data-product-id="${item.id}">−</button>
          <span>${item.quantity}</span>
          <button data-action="increase" data-product-id="${item.id}">+</button>
        </div>
        <strong>${formatCurrency(item.price * item.quantity)}</strong>
      </div>
    `)
    .join('');
}

function renderOrders() {
  updateSummaryMetrics();
  if (!state.orders.length) {
    els.ordersList.innerHTML = '<div class="empty-state">No orders yet. Your latest purchases will appear here.</div>';
    return;
  }

  els.ordersList.innerHTML = state.orders
    .slice(0, 4)
    .map((order) => `
      <div class="history-item">
        <div>
          <strong>Order #${order.id}</strong>
          <span>${order.status}</span>
        </div>
        <strong>${formatCurrency(order.total)}</strong>
      </div>
    `)
    .join('');
}

function addToCart(productId) {
  const product = state.products.find((item) => item.id === Number(productId));
  if (!product) return;

  const existing = state.cart.find((item) => item.id === product.id);
  if (existing) {
    if (existing.quantity >= product.stock) {
      els.orderMessage.textContent = `Only ${product.stock} units are available for ${product.name}.`;
      return;
    }
    existing.quantity += 1;
  } else {
    state.cart.push({ ...product, quantity: 1 });
  }
  els.orderMessage.textContent = '';
  renderCart();
}

function adjustCart(productId, delta) {
  const item = state.cart.find((entry) => entry.id === Number(productId));
  if (!item) return;

  const nextQuantity = item.quantity + delta;
  if (nextQuantity <= 0) {
    state.cart = state.cart.filter((entry) => entry.id !== Number(productId));
  } else {
    item.quantity = nextQuantity;
  }
  renderCart();
}

els.productList.addEventListener('click', (event) => {
  const button = event.target.closest('button[data-product-id]');
  if (button) addToCart(button.dataset.productId);
});

els.orderItems.addEventListener('click', (event) => {
  const button = event.target.closest('button[data-action]');
  if (!button) return;
  const action = button.dataset.action;
  const productId = button.dataset.productId;
  if (action === 'increase') adjustCart(productId, 1);
  if (action === 'decrease') adjustCart(productId, -1);
  if (action === 'remove') adjustCart(productId, -999);
});

els.loginBtn.addEventListener('click', async () => {
  const username = els.username.value.trim();
  const password = els.password.value;
  if (!username || !password) {
    setStatus('Enter both username and password');
    return;
  }

  try {
    const tokenResponse = await fetch('/api/auth/token/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: `username=${encodeURIComponent(username)}&password=${encodeURIComponent(password)}`,
    });

    const tokenData = await tokenResponse.json();
    if (!tokenResponse.ok) throw new Error(tokenData.non_field_errors?.[0] || 'Authentication failed');

    state.token = tokenData.token;
    localStorage.setItem('token', state.token);
    updateAuthUI();
    setStatus(`Signed in as ${username}`);
    await loadOrders();
  } catch (error) {
    setStatus(error.message);
  }
});

els.placeOrderBtn.addEventListener('click', async () => {
  if (!state.token) {
    els.orderMessage.textContent = 'Sign in before placing an order.';
    return;
  }
  if (!state.cart.length) {
    els.orderMessage.textContent = 'Add at least one product first.';
    return;
  }

  try {
    const payload = {
      items: state.cart.map((item) => ({ product_id: item.id, quantity: item.quantity })),
      coupon_code: els.couponCode.value.trim(),
    };

    const order = await fetchJson('/api/orders/place/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });

    els.orderMessage.textContent = `Order placed successfully for ${formatCurrency(order.total)}.`;
    state.cart = [];
    renderCart();
    els.couponCode.value = '';
    await loadOrders();
  } catch (error) {
    els.orderMessage.textContent = error.message;
  }
});

(async function init() {
  updateAuthUI();
  renderCart();
  renderOrders();
  try {
    await loadProducts();
    if (state.token) {
      setStatus('Signed in');
      await loadOrders();
    }
  } catch (error) {
    els.orderMessage.textContent = error.message;
  }
})();
