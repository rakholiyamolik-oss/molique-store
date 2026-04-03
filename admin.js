const loginPanel = document.getElementById("login-panel");
const dashboard = document.getElementById("admin-dashboard");
const loginForm = document.getElementById("login-form");
const loginStatus = document.getElementById("login-status");
const loginUsername = document.getElementById("login-username");
const loginPassword = document.getElementById("login-password");
const logoutBtn = document.getElementById("logout-btn");
const tabProductsBtn = document.getElementById("tab-products");
const tabAddProductBtn = document.getElementById("tab-add-product");
const productsPage = document.getElementById("products-page");
const addProductPage = document.getElementById("add-product-page");

const form = document.getElementById("product-form");
const formTitle = document.getElementById("form-title");
const formStatus = document.getElementById("form-status");
const productsBody = document.getElementById("products-body");
const ordersBody = document.getElementById("orders-body");
const resetBtn = document.getElementById("reset-btn");
const imageUpload = document.getElementById("image-upload");
const imagePreview = document.getElementById("image-preview");

const fields = {
  id: document.getElementById("product-id"),
  name: document.getElementById("name"),
  price: document.getElementById("price"),
  category: document.getElementById("category"),
  description: document.getElementById("description"),
  details: document.getElementById("details"),
  badge: document.getElementById("badge"),
  image: document.getElementById("image"),
  stock: document.getElementById("stock"),
  displayPage: document.getElementById("display-page"),
  showHome: document.getElementById("show-home"),
};

let products = [];

function setStatus(text, isError = false) {
  formStatus.textContent = text;
  formStatus.classList.toggle("error-text", isError);
}

function setLoginStatus(text, isError = false) {
  loginStatus.textContent = text;
  loginStatus.classList.toggle("error-text", isError);
}

function updateImagePreview(src) {
  const value = (src || "").trim();
  if (!value) {
    imagePreview.classList.add("hidden");
    imagePreview.removeAttribute("src");
    return;
  }

  imagePreview.src = value;
  imagePreview.classList.remove("hidden");
}

function showDashboard() {
  loginPanel.classList.add("hidden");
  dashboard.classList.remove("hidden");
  logoutBtn.classList.remove("hidden");
  switchAdminTab("products");
}

function showLogin() {
  loginPanel.classList.remove("hidden");
  dashboard.classList.add("hidden");
  logoutBtn.classList.add("hidden");
}

function switchAdminTab(tab) {
  const showProducts = tab === "products";
  productsPage.classList.toggle("hidden", !showProducts);
  addProductPage.classList.toggle("hidden", showProducts);
  tabProductsBtn.classList.toggle("active", showProducts);
  tabAddProductBtn.classList.toggle("active", !showProducts);
}

function clearForm() {
  fields.id.value = "";
  fields.name.value = "";
  fields.price.value = "";
  fields.category.value = "t-shirt";
  fields.description.value = "";
  fields.details.value = "";
  fields.badge.value = "";
  fields.image.value = "";
  fields.stock.value = "0";
  fields.displayPage.value = "fan-collections";
  fields.showHome.value = "yes";
  imageUpload.value = "";
  updateImagePreview("");
  formTitle.textContent = "Add Product";
  setStatus("");
}

function fillForm(product) {
  fields.id.value = String(product.id);
  fields.name.value = product.name;
  fields.price.value = String(product.price);
  fields.category.value = product.category;
  fields.description.value = product.description;
  fields.details.value = product.details;
  fields.badge.value = product.badge;
  fields.image.value = product.image;
  fields.stock.value = String(product.stock);
  fields.displayPage.value = product.displayPage || "fan-collections";
  fields.showHome.value = product.showHome ? "yes" : "no";
  imageUpload.value = "";
  updateImagePreview(product.image);
  formTitle.textContent = `Edit Product #${product.id}`;
  setStatus("");
  switchAdminTab("add");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function rowTemplate(product) {
  const soldOut = product.stock <= 0;
  return `
    <tr>
      <td>${product.id}</td>
      <td>${product.name}</td>
      <td>${product.stock}</td>
      <td>${product.displayPage}</td>
      <td>${product.showHome ? "Yes" : "No"}</td>
      <td><span class="stock ${soldOut ? "stock-out" : ""}">${soldOut ? "Sold Out" : "In Stock"}</span></td>
      <td><button class="cart-toggle" data-edit-id="${product.id}">Edit</button></td>
    </tr>
  `;
}

function orderRowTemplate(order) {
  return `
    <tr>
      <td>${order.id}</td>
      <td>${order.customerName}</td>
      <td>${order.email}</td>
      <td>${new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(Number(order.totalAmount))}</td>
      <td>${order.status}</td>
      <td>${new Date(order.createdAt).toLocaleString()}</td>
    </tr>
  `;
}

function renderTable() {
  if (!products.length) {
    productsBody.innerHTML = '<tr><td colspan="7">No products found.</td></tr>';
    return;
  }
  productsBody.innerHTML = products.map(rowTemplate).join("");
}

function renderOrders(orders) {
  if (!orders.length) {
    ordersBody.innerHTML = '<tr><td colspan="6">No orders yet.</td></tr>';
    return;
  }
  ordersBody.innerHTML = orders.map(orderRowTemplate).join("");
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Request failed.");
  }
  return data;
}

async function loadProducts() {
  products = await fetchJson("/api/products");
  renderTable();
}

async function loadOrders() {
  const orders = await fetchJson("/api/orders");
  renderOrders(orders);
}

async function loadDashboardData() {
  await Promise.all([loadProducts(), loadOrders()]);
}

function collectPayload() {
  return {
    name: fields.name.value.trim(),
    price: Number(fields.price.value),
    category: fields.category.value,
    description: fields.description.value.trim(),
    details: fields.details.value.trim(),
    badge: fields.badge.value.trim(),
    image: fields.image.value.trim(),
    stock: Number(fields.stock.value),
    displayPage: fields.displayPage.value,
    showHome: fields.showHome.value === "yes",
  };
}

function payloadHasErrors(payload) {
  return (
    !payload.name ||
    Number.isNaN(payload.price) ||
    payload.price < 0 ||
    !payload.category ||
    !payload.description ||
    !payload.details ||
    !payload.badge ||
    !payload.image ||
    !Number.isInteger(payload.stock) ||
    payload.stock < 0 ||
    !payload.displayPage
  );
}

tabProductsBtn.addEventListener("click", () => {
  switchAdminTab("products");
});

tabAddProductBtn.addEventListener("click", () => {
  switchAdminTab("add");
});

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await fetchJson("/api/admin/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: loginUsername.value.trim(),
        password: loginPassword.value,
      }),
    });

    setLoginStatus("");
    loginPassword.value = "";
    showDashboard();
    clearForm();
    await loadDashboardData();
  } catch (error) {
    setLoginStatus(error.message || "Login failed.", true);
  }
});

logoutBtn.addEventListener("click", async () => {
  try {
    await fetchJson("/api/admin/logout", { method: "POST" });
  } catch {
    // Ignore logout errors and reset UI anyway.
  }
  showLogin();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = collectPayload();

  if (payloadHasErrors(payload)) {
    setStatus("Please fill all fields correctly.", true);
    return;
  }

  const editId = fields.id.value;
  const endpoint = editId ? `/api/products/${editId}` : "/api/products";
  const method = editId ? "PUT" : "POST";

  try {
    await fetchJson(endpoint, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    setStatus(editId ? "Product updated." : "Product created.");
    clearForm();
    await loadProducts();
  } catch (error) {
    if (error.message === "Unauthorized.") {
      showLogin();
      setLoginStatus("Session expired. Please log in again.", true);
      return;
    }
    setStatus(error.message || "Failed to save product.", true);
  }
});

productsBody.addEventListener("click", (event) => {
  const target = event.target;
  if (!(target instanceof HTMLElement)) return;
  const id = Number(target.dataset.editId);
  if (!id) return;

  const product = products.find((item) => item.id === id);
  if (!product) return;
  fillForm(product);
});

resetBtn.addEventListener("click", () => {
  clearForm();
});

fields.image.addEventListener("input", () => {
  updateImagePreview(fields.image.value);
});

imageUpload.addEventListener("change", () => {
  const [file] = imageUpload.files || [];
  if (!file) return;

  const reader = new FileReader();
  reader.onload = () => {
    const dataUrl = typeof reader.result === "string" ? reader.result : "";
    fields.image.value = dataUrl;
    updateImagePreview(dataUrl);
  };
  reader.readAsDataURL(file);
});

async function init() {
  showLogin();
  clearForm();

  try {
    const session = await fetchJson("/api/admin/session");
    if (session.authenticated) {
      showDashboard();
      await loadDashboardData();
    }
  } catch {
    setLoginStatus("Could not connect to backend API. Start server.py first.", true);
  }
}

init();
