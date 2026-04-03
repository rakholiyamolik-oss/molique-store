# MoliQue' (Anime Wear Store)

A full-stack e-commerce starter for anime-inspired T-shirts and hoodies.

## Features
- Customer storefront with product listing, filters, cart, and checkout modal
- Dedicated product details page for each product
- Actual product images rendered on listing and detail pages
- Stock-aware cart behavior (cannot add beyond available stock)
- Automatic `Sold Out` badge/button when stock is `0`
- Admin login-protected dashboard to create and edit products
- Order storage in backend when checkout is submitted
- SQLite-backed backend API with persistent product storage
- Red and white storefront theme

## Run locally
1. Start backend server:
   - `python server.py`
2. Open in browser:
   - Store: `http://127.0.0.1:8000/index.html`
   - Admin: `http://127.0.0.1:8000/admin.html`

## Admin capabilities
From `admin.html`, you can add or update:
- Product name
- Image URL
- Description
- Details
- Badge
- Category
- Price
- Stock

When stock is set to `0`, the customer pages automatically show the product as `Sold Out` and disable add-to-cart.
Default admin login is `admin` / `admin123` (change with env vars: `MOLIQUE_ADMIN_USER`, `MOLIQUE_ADMIN_PASS`).

## API endpoints
- `GET /api/admin/session` - check admin auth state
- `POST /api/admin/login` - admin login
- `POST /api/admin/logout` - admin logout
- `GET /api/products` - list all products
- `GET /api/products/:id` - get one product
- `POST /api/products` - create product
- `PUT /api/products/:id` - update product
- `POST /api/orders` - place a customer order and decrement stock
- `GET /api/orders` - list orders (admin only)

## Project files
- `server.py` - backend server + SQLite API
- `store.db` - SQLite database (auto-created)
- `index.html` - storefront home page
- `product.html` - product details page
- `admin.html` - admin dashboard
- `app.js` - storefront logic
- `product.js` - product page logic
- `admin.js` - admin CRUD logic
- `styles.css` - shared styling
