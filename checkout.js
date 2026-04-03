const CART_KEY = "molique_cart";

const cartItemsEl = document.getElementById("checkout-cart-items");
const totalEl = document.getElementById("checkout-total");
const form = document.getElementById("checkout-page-form");
const statusEl = document.getElementById("checkout-page-status");
const placeOrderBtn = document.getElementById("place-order-btn");

const nameInput = document.getElementById("page-name");
const emailInput = document.getElementById("page-email");
const addressInput = document.getElementById("page-address");

let products = [];
let cart = {};

function formatPrice(value) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(value);
}

function readCart() {
  try {
    const raw = localStorage.getItem(CART_KEY);
    if (!raw) return {};
    return JSON.parse(raw);
  } catch {
    localStorage.removeItem(CART_KEY);
    return {};
  }
}

function writeCart(next) {
  localStorage.setItem(CART_KEY, JSON.stringify(next));
}

function getLineItems() {
  return Object.entries(cart)
    .map(([id, qty]) => {
      const productId = Number(id);
      const quantity = Number(qty);
      const product = products.find((p) => p.id === productId);
      if (!product || quantity <= 0) return null;
      const safeQty = Math.min(quantity, product.stock);
      if (safeQty <= 0) return null;
      return {
        product,
        quantity: safeQty,
        lineTotal: product.price * safeQty,
      };
    })
    .filter(Boolean);
}

function render() {
  const items = getLineItems();

  if (!items.length) {
    cartItemsEl.innerHTML = '<p class="empty-state">Your cart is empty. Add products first.</p>';
    totalEl.textContent = formatPrice(0);
    placeOrderBtn.disabled = true;
    return;
  }

  placeOrderBtn.disabled = false;

  cartItemsEl.innerHTML = items
    .map(
      (item) => `
        <div class="checkout-item-row">
          <div class="checkout-item-main">
            <span>${item.product.name}</span>
            <div class="checkout-qty">
              <button type="button" data-action="dec" data-id="${item.product.id}">-</button>
              <span>${item.quantity}</span>
              <button type="button" data-action="inc" data-id="${item.product.id}" ${item.quantity >= item.product.stock ? "disabled" : ""}>+</button>
              <button type="button" class="remove-btn" data-action="remove" data-id="${item.product.id}">Remove</button>
            </div>
          </div>
          <strong>${formatPrice(item.lineTotal)}</strong>
        </div>
      `
    )
    .join("");

  const total = items.reduce((sum, item) => sum + item.lineTotal, 0);
  totalEl.textContent = formatPrice(total);
}

function updateQty(productId, action) {
  const id = Number(productId);
  const product = products.find((p) => p.id === id);
  if (!product) return;

  const current = Number(cart[id] ?? 0);
  if (action === "remove") {
    delete cart[id];
  } else if (action === "dec") {
    const next = current - 1;
    if (next <= 0) delete cart[id];
    else cart[id] = next;
  } else if (action === "inc") {
    if (current < product.stock) {
      cart[id] = current + 1;
    }
  }

  writeCart(cart);
  render();
}

async function loadProducts() {
  const response = await fetch("/api/products");
  if (!response.ok) throw new Error("Could not load products.");
  products = await response.json();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const items = getLineItems().map((item) => ({
    productId: item.product.id,
    quantity: item.quantity,
  }));

  if (!items.length) {
    statusEl.textContent = "Your cart is empty.";
    statusEl.classList.add("error-text");
    return;
  }

  placeOrderBtn.disabled = true;
  statusEl.textContent = "";

  try {
    const response = await fetch("/api/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        customerName: nameInput.value.trim(),
        email: emailInput.value.trim(),
        shippingAddress: addressInput.value.trim(),
        items,
      }),
    });

    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not place order.");

    cart = {};
    writeCart(cart);
    form.reset();
    statusEl.textContent = `Order #${result.id} placed successfully.`;
    statusEl.classList.remove("error-text");

    await loadProducts();
    render();
  } catch (error) {
    statusEl.textContent = error.message || "Could not place order.";
    statusEl.classList.add("error-text");
  } finally {
    placeOrderBtn.disabled = false;
  }
});

cartItemsEl.addEventListener("click", (event) => {
  const target = event.target;
  if (!(target instanceof HTMLElement)) return;
  const action = target.dataset.action;
  const id = target.dataset.id;
  if (!action || !id) return;
  updateQty(id, action);
});

async function init() {
  cart = readCart();

  try {
    await loadProducts();
    render();
  } catch {
    cartItemsEl.innerHTML = '<p class="empty-state">Could not load products. Please refresh.</p>';
    placeOrderBtn.disabled = true;
  }
}

init();
