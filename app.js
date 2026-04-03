const CART_KEY = "molique_cart";

const cart = new Map();
let products = [];

const productGrid = document.getElementById("product-grid");
const searchInput = document.getElementById("search-input");
const categorySelect = document.getElementById("category-select");
const cartCount = document.getElementById("cart-count");

function formatPrice(value) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(value);
}

function loadCartFromStorage() {
  try {
    const raw = localStorage.getItem(CART_KEY);
    if (!raw) return;
    const parsed = JSON.parse(raw);
    Object.entries(parsed).forEach(([id, qty]) => {
      const productId = Number(id);
      const amount = Number(qty);
      if (productId && amount > 0) cart.set(productId, amount);
    });
  } catch {
    localStorage.removeItem(CART_KEY);
  }
}

function saveCartToStorage() {
  const snapshot = {};
  cart.forEach((qty, id) => {
    snapshot[id] = qty;
  });
  localStorage.setItem(CART_KEY, JSON.stringify(snapshot));
}

function updateCartCount() {
  const total = [...cart.values()].reduce((sum, qty) => sum + qty, 0);
  cartCount.textContent = String(total);
}

async function fetchProducts() {
  const response = await fetch("/api/products");
  if (!response.ok) {
    throw new Error("Could not load products.");
  }
  products = await response.json();
}

function getHomeProducts() {
  return products.filter((product) => product.showHome);
}

function refreshCategoryOptions() {
  const current = categorySelect.value;
  const homeProducts = getHomeProducts();
  const categories = [...new Set(homeProducts.map((p) => p.category))];
  categorySelect.innerHTML = '<option value="all">All categories</option>';

  categories.forEach((category) => {
    const option = document.createElement("option");
    option.value = category;
    option.textContent = category
      .split("-")
      .map((part) => part[0].toUpperCase() + part.slice(1))
      .join(" ");
    categorySelect.append(option);
  });

  categorySelect.value = categories.includes(current) ? current : "all";
}

function createProductCard(product) {
  const card = document.createElement("article");
  card.className = "card";
  const soldOut = product.stock <= 0;
  const lowStock = product.stock > 0 && product.stock < 10;
  const stockLabel = soldOut ? "Sold Out" : lowStock ? "Only a few Pieces left" : "";

  card.innerHTML = `
    <img class="product-image" src="${product.image}" alt="${product.name}" loading="lazy" />
    <span class="category">${product.category}</span>
    <h4>${product.name}</h4>
    <p>${product.description}</p>
    <a class="product-link" href="./product.html?id=${product.id}">View Product</a>
    <div class="price-row">
      <span class="price">${formatPrice(product.price)}</span>
      ${stockLabel ? `<span class="stock ${soldOut ? "stock-out" : ""}">${stockLabel}</span>` : ""}
    </div>
    <button class="cta ${soldOut ? "disabled-btn" : ""}" data-id="${product.id}" ${soldOut ? "disabled" : ""}>
      ${soldOut ? "Sold Out" : "Add to Cart"}
    </button>
  `;

  const image = card.querySelector(".product-image");
  if (image instanceof HTMLImageElement) {
    image.addEventListener("error", () => {
      image.src = "./placeholder-product.svg";
    });
  }

  return card;
}

function renderProducts() {
  const term = searchInput.value.trim().toLowerCase();
  const selectedCategory = categorySelect.value;

  const visible = getHomeProducts().filter((product) => {
    const matchesTerm = !term || product.name.toLowerCase().includes(term) || product.description.toLowerCase().includes(term);
    const matchesCategory = selectedCategory === "all" || product.category === selectedCategory;
    return matchesTerm && matchesCategory;
  });

  productGrid.innerHTML = "";
  if (!visible.length) {
    productGrid.innerHTML = '<p class="empty-state">No products match your search.</p>';
    return;
  }

  visible.forEach((product) => productGrid.append(createProductCard(product)));
}

function addToCart(id) {
  const product = products.find((item) => item.id === id);
  if (!product || product.stock <= 0) return;

  const current = cart.get(id) ?? 0;
  if (current >= product.stock) return;

  cart.set(id, current + 1);
  saveCartToStorage();
  updateCartCount();
}

productGrid.addEventListener("click", (event) => {
  const target = event.target;
  if (!(target instanceof HTMLElement)) return;
  const id = Number(target.dataset.id);
  if (target.matches("button[data-id]")) addToCart(id);
});

searchInput.addEventListener("input", renderProducts);
categorySelect.addEventListener("change", renderProducts);

async function init() {
  loadCartFromStorage();
  updateCartCount();

  try {
    await fetchProducts();
    refreshCategoryOptions();
    renderProducts();
  } catch {
    productGrid.innerHTML = '<p class="empty-state">Could not load products. Start the backend server and refresh.</p>';
  }
}

init();
