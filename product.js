const CART_KEY = "molique_cart";
const pageRoot = document.getElementById("product-page");

function formatPrice(value) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(value);
}

function getProductIdFromUrl() {
  const params = new URLSearchParams(window.location.search);
  return Number(params.get("id"));
}

function readCartFromStorage() {
  try {
    const raw = localStorage.getItem(CART_KEY);
    if (!raw) return {};
    return JSON.parse(raw);
  } catch {
    localStorage.removeItem(CART_KEY);
    return {};
  }
}

function writeCartToStorage(cart) {
  localStorage.setItem(CART_KEY, JSON.stringify(cart));
}

async function fetchProductById(id) {
  const response = await fetch(`/api/products/${id}`);
  if (!response.ok) {
    throw new Error("Product not found");
  }
  return response.json();
}

function addProductToCart(product) {
  if (product.stock <= 0) return false;
  const cart = readCartFromStorage();
  const current = Number(cart[product.id] ?? 0);
  if (current >= product.stock) return false;
  cart[product.id] = current + 1;
  writeCartToStorage(cart);
  return true;
}

function productTemplate(product) {
  const soldOut = product.stock <= 0;
  const lowStock = product.stock > 0 && product.stock < 10;
  const stockLabel = soldOut ? "Sold Out" : lowStock ? "Only a few Pieces left" : "";
  return `
    <section class="product-layout">
      <div class="product-visual">
        <div class="visual-badge">${product.badge}</div>
        <img class="product-detail-image" src="${product.image}" alt="${product.name}" />
      </div>
      <div class="product-info">
        <p class="eyebrow">${product.category}</p>
        <h2>${product.name}</h2>
        <p class="hero-copy">${product.description}</p>
        <p class="product-details">${product.details}</p>
        <p class="product-price">${formatPrice(product.price)}</p>
        ${stockLabel ? `<p class="stock ${soldOut ? "stock-out" : ""}">${stockLabel}</p>` : ""}

        <div class="detail-actions">
          <a class="cta" href="./index.html">Continue Shopping</a>
          <a class="cart-toggle" href="./checkout.html">Checkout</a>
          <button class="cart-toggle ${soldOut ? "disabled-btn" : ""}" type="button" data-add-product="${product.id}" ${soldOut ? "disabled" : ""}>
            ${soldOut ? "Sold Out" : "Add to Cart"}
          </button>
        </div>
      </div>
    </section>
  `;
}

function renderNotFound() {
  pageRoot.innerHTML = `
    <section class="product-layout">
      <div class="product-info">
        <h2>Product not found</h2>
        <p class="hero-copy">The product you requested does not exist. Please return to the collection.</p>
        <a class="cta" href="./index.html">Back to Collection</a>
      </div>
    </section>
  `;
}

async function render() {
  const id = getProductIdFromUrl();
  if (!id) {
    renderNotFound();
    return;
  }

  try {
    const product = await fetchProductById(id);
    pageRoot.innerHTML = productTemplate(product);
    const image = pageRoot.querySelector(".product-detail-image");
    if (image instanceof HTMLImageElement) {
      image.addEventListener("error", () => {
        image.src = "./placeholder-product.svg";
      });
    }
    const addButton = pageRoot.querySelector("[data-add-product]");

    if (addButton instanceof HTMLButtonElement && product.stock > 0) {
      addButton.addEventListener("click", () => {
        const added = addProductToCart(product);
        if (!added) {
          addButton.textContent = "Stock limit reached";
        } else {
          addButton.textContent = "Added";
        }

        setTimeout(() => {
          addButton.textContent = "Add to Cart";
        }, 1200);
      });
    }
  } catch {
    renderNotFound();
  }
}

render();
