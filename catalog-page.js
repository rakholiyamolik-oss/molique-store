const page = document.body.dataset.catalogPage;
const grid = document.getElementById("catalog-grid");

function formatPrice(value) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(value);
}

function filterProducts(products) {
  return products.filter((product) => product.displayPage === page);
}

function cardTemplate(product) {
  const soldOut = product.stock <= 0;
  const lowStock = product.stock > 0 && product.stock < 10;
  const stockLabel = soldOut ? "Sold Out" : lowStock ? "Only a few Pieces left" : "";
  return `
    <article class="card">
      <img class="product-image" src="${product.image}" alt="${product.name}" loading="lazy" />
      <span class="category">${product.category}</span>
      <h4>${product.name}</h4>
      <p>${product.description}</p>
      <a class="product-link" href="./product.html?id=${product.id}">View Product</a>
      <div class="price-row">
        <span class="price">${formatPrice(product.price)}</span>
        ${stockLabel ? `<span class="stock ${soldOut ? "stock-out" : ""}">${stockLabel}</span>` : ""}
      </div>
    </article>
  `;
}

async function init() {
  try {
    const response = await fetch("/api/products");
    if (!response.ok) throw new Error("Could not load products.");
    const products = await response.json();
    const filtered = filterProducts(products);

    if (!filtered.length) {
      grid.innerHTML = '<p class="empty-state">No products in this section right now.</p>';
      return;
    }

    grid.innerHTML = filtered.map(cardTemplate).join("");
    grid.querySelectorAll("img.product-image").forEach((image) => {
      image.addEventListener("error", () => {
        image.src = "./placeholder-product.svg";
      });
    });
  } catch {
    grid.innerHTML = '<p class="empty-state">Could not load products. Please refresh.</p>';
  }
}

init();
