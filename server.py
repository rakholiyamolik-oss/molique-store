import json
import os
import secrets
import sqlite3
import hashlib
import re
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "store.db"
SESSION_COOKIE_NAME = "molique_admin_session"
CUSTOMER_SESSION_COOKIE_NAME = "molique_customer_session"
ADMIN_USERNAME = os.environ.get("MOLIQUE_ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("MOLIQUE_ADMIN_PASS", "admin123")
SESSIONS = set()
CUSTOMER_SESSIONS = {}

SEED_PRODUCTS = [
    {
        "name": "Shonen Blaze Tee",
        "price": 34.99,
        "category": "t-shirt",
        "description": "Bold anime-inspired front graphic in everyday streetwear fit.",
        "details": "Midweight 180 GSM cotton, unisex cut, and high-detail print made for long-lasting color.",
        "badge": "Best Seller",
        "image": "https://source.unsplash.com/1200x1200/?anime,tshirt,streetwear",
        "stock": 14,
        "displayPage": "fan-collections",
        "showHome": 1,
    },
    {
        "name": "Kawaii Street Tee",
        "price": 31.50,
        "category": "t-shirt",
        "description": "Soft cotton tee with pastel anime vibe and clean graphic look.",
        "details": "Relaxed fit with smooth combed cotton and breathable finish for all-day comfort.",
        "badge": "New",
        "image": "https://source.unsplash.com/1200x1200/?pastel,tshirt,fashion",
        "stock": 10,
        "displayPage": "slogans",
        "showHome": 1,
    },
    {
        "name": "Mecha Mode Hoodie",
        "price": 59.00,
        "category": "hoodie",
        "description": "Heavyweight hoodie with mecha-inspired artwork style.",
        "details": "320 GSM fleece hoodie with kangaroo pocket and adjustable drawstrings for winter-ready comfort.",
        "badge": "Premium",
        "image": "https://source.unsplash.com/1200x1200/?hoodie,streetwear,red",
        "stock": 8,
        "displayPage": "character",
        "showHome": 1,
    },
    {
        "name": "Night Shinobi Hoodie",
        "price": 62.99,
        "category": "hoodie",
        "description": "Dark-fleece hoodie inspired by stealth anime aesthetics.",
        "details": "Oversized drop-shoulder fit with premium brushed interior and bold back graphic style.",
        "badge": "Fan Favorite",
        "image": "https://source.unsplash.com/1200x1200/?black,hoodie,urban",
        "stock": 6,
        "displayPage": "character",
        "showHome": 0,
    },
    {
        "name": "Retro Manga Tee",
        "price": 29.99,
        "category": "t-shirt",
        "description": "Classic manga-panel artwork printed on a lightweight tee.",
        "details": "Breathable fabric tuned for all-day wear with sharp line-art print quality.",
        "badge": "Budget Pick",
        "image": "https://source.unsplash.com/1200x1200/?graphic,tshirt,white",
        "stock": 16,
        "displayPage": "slogans",
        "showHome": 1,
    },
    {
        "name": "Spirit Arc Hoodie",
        "price": 64.00,
        "category": "hoodie",
        "description": "Oversized hoodie with cinematic anime arc energy.",
        "details": "Thick brushed interior, structured hood, and premium print finish for standout visuals.",
        "badge": "Limited",
        "image": "https://source.unsplash.com/1200x1200/?oversized,hoodie,fashion",
        "stock": 5,
        "displayPage": "fan-collections",
        "showHome": 0,
    },
]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price REAL NOT NULL CHECK(price >= 0),
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                details TEXT NOT NULL,
                badge TEXT NOT NULL,
                image TEXT NOT NULL,
                stock INTEGER NOT NULL CHECK(stock >= 0),
                display_page TEXT NOT NULL DEFAULT 'fan-collections',
                show_home INTEGER NOT NULL DEFAULT 1 CHECK(show_home IN (0, 1))
            )
            """
        )

        # Lightweight migration for existing databases created before these columns existed.
        product_columns = {row["name"] for row in conn.execute("PRAGMA table_info(products)").fetchall()}
        if "display_page" not in product_columns:
            conn.execute("ALTER TABLE products ADD COLUMN display_page TEXT NOT NULL DEFAULT 'fan-collections'")
        if "show_home" not in product_columns:
            conn.execute("ALTER TABLE products ADD COLUMN show_home INTEGER NOT NULL DEFAULT 1 CHECK(show_home IN (0, 1))")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                email TEXT NOT NULL,
                shipping_address TEXT NOT NULL,
                total_amount REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                delivery_partner TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT ''
            )
            """
        )

        order_columns = {row["name"] for row in conn.execute("PRAGMA table_info(orders)").fetchall()}
        if "delivery_partner" not in order_columns:
            conn.execute("ALTER TABLE orders ADD COLUMN delivery_partner TEXT NOT NULL DEFAULT ''")
        if "notes" not in order_columns:
            conn.execute("ALTER TABLE orders ADD COLUMN notes TEXT NOT NULL DEFAULT ''")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                unit_price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                line_total REAL NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        existing = conn.execute("SELECT COUNT(*) AS count FROM products").fetchone()["count"]
        if existing == 0:
            conn.executemany(
                """
                INSERT INTO products (name, price, category, description, details, badge, image, stock, display_page, show_home)
                VALUES (:name, :price, :category, :description, :details, :badge, :image, :stock, :displayPage, :showHome)
                """,
                SEED_PRODUCTS,
            )


def row_to_product(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "price": row["price"],
        "category": row["category"],
        "description": row["description"],
        "details": row["details"],
        "badge": row["badge"],
        "image": row["image"],
        "stock": row["stock"],
        "displayPage": row["display_page"],
        "showHome": bool(row["show_home"]),
    }


def parse_body(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0:
        return None
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        return None


def parse_cookies(handler):
    header = handler.headers.get("Cookie", "")
    cookies = {}
    for part in header.split(";"):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        cookies[key.strip()] = value.strip()
    return cookies


def validate_product_payload(payload, partial=False):
    required = ["name", "price", "category", "description", "details", "badge", "image", "stock", "displayPage", "showHome"]
    if not isinstance(payload, dict):
        return None, "Payload must be a JSON object."

    if not partial:
        for field in required:
            if field not in payload:
                return None, f"Missing required field: {field}"

    cleaned = {}
    fields = required if not partial else [f for f in required if f in payload]

    for field in fields:
        value = payload.get(field)
        if field in {"name", "category", "description", "details", "badge", "image"}:
            if not isinstance(value, str) or not value.strip():
                return None, f"{field} must be a non-empty string."
            cleaned[field] = value.strip()
        elif field == "displayPage":
            allowed_pages = {"fan-collections", "slogans", "character"}
            if not isinstance(value, str) or value not in allowed_pages:
                return None, "displayPage must be one of: fan-collections, slogans, character."
            cleaned[field] = value
        elif field == "showHome":
            if isinstance(value, bool):
                cleaned[field] = 1 if value else 0
            elif value in (0, 1):
                cleaned[field] = int(value)
            else:
                return None, "showHome must be true/false."
        elif field == "price":
            try:
                number = float(value)
            except (TypeError, ValueError):
                return None, "price must be a valid number."
            if number < 0:
                return None, "price cannot be negative."
            cleaned[field] = round(number, 2)
        elif field == "stock":
            try:
                stock = int(value)
            except (TypeError, ValueError):
                return None, "stock must be an integer."
            if stock < 0:
                return None, "stock cannot be negative."
            cleaned[field] = stock

    return cleaned, None


def validate_order_payload(payload):
    if not isinstance(payload, dict):
        return None, "Payload must be a JSON object."

    shipping_address = str(payload.get("shippingAddress", "")).strip()
    items = payload.get("items")

    if not shipping_address:
        return None, "shippingAddress is required."
    if not isinstance(items, list) or not items:
        return None, "items must be a non-empty list."

    cleaned_items = []
    for item in items:
        if not isinstance(item, dict):
            return None, "Each item must be an object."
        try:
            product_id = int(item.get("productId"))
            quantity = int(item.get("quantity"))
        except (TypeError, ValueError):
            return None, "Each item must include valid productId and quantity."

        if product_id <= 0 or quantity <= 0:
            return None, "productId and quantity must be positive."

        cleaned_items.append({"productId": product_id, "quantity": quantity})

    return {"shippingAddress": shipping_address, "items": cleaned_items}, None


def is_valid_email(email):
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email))


def hash_password(password, salt):
    return hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()


def build_password_hash(password):
    salt = secrets.token_hex(8)
    return f"{salt}${hash_password(password, salt)}"


def verify_password(password, stored_hash):
    if "$" not in stored_hash:
        return False
    salt, digest = stored_hash.split("$", 1)
    return hash_password(password, salt) == digest


def get_order_with_items(conn, order_id):
    order_row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order_row:
        return None

    item_rows = conn.execute("SELECT * FROM order_items WHERE order_id = ? ORDER BY id ASC", (order_id,)).fetchall()
    items = [
        {
            "id": item["id"],
            "productId": item["product_id"],
            "productName": item["product_name"],
            "unitPrice": item["unit_price"],
            "quantity": item["quantity"],
            "lineTotal": item["line_total"],
        }
        for item in item_rows
    ]

    return {
        "id": order_row["id"],
        "customerName": order_row["customer_name"],
        "email": order_row["email"],
        "shippingAddress": order_row["shipping_address"],
        "totalAmount": order_row["total_amount"],
        "status": order_row["status"],
        "createdAt": order_row["created_at"],
        "deliveryPartner": order_row["delivery_partner"],
        "notes": order_row["notes"],
        "items": items,
    }


class StoreHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, payload, status=HTTPStatus.OK, extra_headers=None):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def get_session_token(self):
        cookies = parse_cookies(self)
        return cookies.get(SESSION_COOKIE_NAME)

    def get_customer_session_token(self):
        cookies = parse_cookies(self)
        return cookies.get(CUSTOMER_SESSION_COOKIE_NAME)

    def is_admin_authenticated(self):
        token = self.get_session_token()
        return token in SESSIONS

    def get_customer_user_id(self):
        token = self.get_customer_session_token()
        return CUSTOMER_SESSIONS.get(token)

    def require_admin(self):
        if not self.is_admin_authenticated():
            self.send_json({"error": "Unauthorized."}, status=HTTPStatus.UNAUTHORIZED)
            return False
        return True

    def require_customer(self):
        if not self.get_customer_user_id():
            self.send_json({"error": "Login required."}, status=HTTPStatus.UNAUTHORIZED)
            return False
        return True

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/api/admin/session":
            self.send_json(
                {
                    "authenticated": self.is_admin_authenticated(),
                    "username": ADMIN_USERNAME if self.is_admin_authenticated() else None,
                }
            )
            return

        if path == "/api/auth/session":
            user_id = self.get_customer_user_id()
            if not user_id:
                self.send_json({"authenticated": False, "user": None})
                return
            with get_conn() as conn:
                user = conn.execute("SELECT id, full_name, email FROM users WHERE id = ?", (int(user_id),)).fetchone()
            if not user:
                self.send_json({"authenticated": False, "user": None})
                return
            self.send_json(
                {
                    "authenticated": True,
                    "user": {"id": user["id"], "fullName": user["full_name"], "email": user["email"]},
                }
            )
            return

        if path == "/api/products":
            with get_conn() as conn:
                rows = conn.execute("SELECT * FROM products ORDER BY id ASC").fetchall()
            self.send_json([row_to_product(r) for r in rows])
            return

        if path == "/api/orders":
            if not self.require_admin():
                return
            with get_conn() as conn:
                order_rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
                item_rows = conn.execute("SELECT * FROM order_items ORDER BY id ASC").fetchall()

            order_items_map = {}
            for item in item_rows:
                order_items_map.setdefault(item["order_id"], []).append(
                    {
                        "id": item["id"],
                        "productId": item["product_id"],
                        "productName": item["product_name"],
                        "unitPrice": item["unit_price"],
                        "quantity": item["quantity"],
                        "lineTotal": item["line_total"],
                    }
                )

            orders = []
            for order in order_rows:
                orders.append(
                    {
                        "id": order["id"],
                        "customerName": order["customer_name"],
                        "email": order["email"],
                        "shippingAddress": order["shipping_address"],
                        "totalAmount": order["total_amount"],
                        "status": order["status"],
                        "createdAt": order["created_at"],
                        "deliveryPartner": order["delivery_partner"],
                        "notes": order["notes"],
                        "items": order_items_map.get(order["id"], []),
                    }
                )

            self.send_json(orders)
            return

        if path.startswith("/api/orders/"):
            if not self.require_admin():
                return
            order_id = path.split("/")[-1]
            if not order_id.isdigit():
                self.send_json({"error": "Invalid order id."}, status=HTTPStatus.BAD_REQUEST)
                return

            with get_conn() as conn:
                order = get_order_with_items(conn, int(order_id))
            if not order:
                self.send_json({"error": "Order not found."}, status=HTTPStatus.NOT_FOUND)
                return
            self.send_json(order)
            return

        if path.startswith("/api/products/"):
            product_id = path.split("/")[-1]
            if not product_id.isdigit():
                self.send_json({"error": "Invalid product id."}, status=HTTPStatus.BAD_REQUEST)
                return
            with get_conn() as conn:
                row = conn.execute("SELECT * FROM products WHERE id = ?", (int(product_id),)).fetchone()
            if not row:
                self.send_json({"error": "Product not found."}, status=HTTPStatus.NOT_FOUND)
                return
            self.send_json(row_to_product(row))
            return

        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path

        if path == "/api/auth/register":
            payload = parse_body(self)
            if not isinstance(payload, dict):
                self.send_json({"error": "Invalid JSON payload."}, status=HTTPStatus.BAD_REQUEST)
                return

            full_name = str(payload.get("fullName", "")).strip()
            email = str(payload.get("email", "")).strip().lower()
            password = str(payload.get("password", ""))

            if not full_name:
                self.send_json({"error": "Full name is required."}, status=HTTPStatus.BAD_REQUEST)
                return
            if not is_valid_email(email):
                self.send_json({"error": "Valid email is required."}, status=HTTPStatus.BAD_REQUEST)
                return
            if len(password) < 6:
                self.send_json({"error": "Password must be at least 6 characters."}, status=HTTPStatus.BAD_REQUEST)
                return

            try:
                with get_conn() as conn:
                    cursor = conn.execute(
                        "INSERT INTO users (full_name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                        (full_name, email, build_password_hash(password), datetime.now(timezone.utc).isoformat()),
                    )
                    user_id = cursor.lastrowid
            except sqlite3.IntegrityError:
                self.send_json({"error": "Email already registered."}, status=HTTPStatus.BAD_REQUEST)
                return

            token = secrets.token_urlsafe(24)
            CUSTOMER_SESSIONS[token] = int(user_id)
            cookie = f"{CUSTOMER_SESSION_COOKIE_NAME}={token}; HttpOnly; Path=/; SameSite=Lax"
            self.send_json({"ok": True}, status=HTTPStatus.CREATED, extra_headers={"Set-Cookie": cookie})
            return

        if path == "/api/auth/login":
            payload = parse_body(self)
            if not isinstance(payload, dict):
                self.send_json({"error": "Invalid JSON payload."}, status=HTTPStatus.BAD_REQUEST)
                return

            email = str(payload.get("email", "")).strip().lower()
            password = str(payload.get("password", ""))
            with get_conn() as conn:
                user = conn.execute("SELECT id, password_hash FROM users WHERE email = ?", (email,)).fetchone()

            if not user or not verify_password(password, user["password_hash"]):
                self.send_json({"error": "Invalid email or password."}, status=HTTPStatus.UNAUTHORIZED)
                return

            token = secrets.token_urlsafe(24)
            CUSTOMER_SESSIONS[token] = int(user["id"])
            cookie = f"{CUSTOMER_SESSION_COOKIE_NAME}={token}; HttpOnly; Path=/; SameSite=Lax"
            self.send_json({"ok": True}, extra_headers={"Set-Cookie": cookie})
            return

        if path == "/api/auth/logout":
            token = self.get_customer_session_token()
            if token in CUSTOMER_SESSIONS:
                CUSTOMER_SESSIONS.pop(token, None)
            clear_cookie = f"{CUSTOMER_SESSION_COOKIE_NAME}=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax"
            self.send_json({"ok": True}, extra_headers={"Set-Cookie": clear_cookie})
            return

        if path == "/api/admin/login":
            payload = parse_body(self)
            if not isinstance(payload, dict):
                self.send_json({"error": "Invalid JSON payload."}, status=HTTPStatus.BAD_REQUEST)
                return

            username = str(payload.get("username", "")).strip()
            password = str(payload.get("password", "")).strip()

            if username != ADMIN_USERNAME or password != ADMIN_PASSWORD:
                self.send_json({"error": "Invalid admin credentials."}, status=HTTPStatus.UNAUTHORIZED)
                return

            token = secrets.token_urlsafe(24)
            SESSIONS.add(token)
            cookie = f"{SESSION_COOKIE_NAME}={token}; HttpOnly; Path=/; SameSite=Lax"
            self.send_json({"ok": True}, extra_headers={"Set-Cookie": cookie})
            return

        if path == "/api/admin/logout":
            token = self.get_session_token()
            if token in SESSIONS:
                SESSIONS.remove(token)
            clear_cookie = f"{SESSION_COOKIE_NAME}=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax"
            self.send_json({"ok": True}, extra_headers={"Set-Cookie": clear_cookie})
            return

        if path == "/api/products":
            if not self.require_admin():
                return
            payload = parse_body(self)
            cleaned, error = validate_product_payload(payload, partial=False)
            if error:
                self.send_json({"error": error}, status=HTTPStatus.BAD_REQUEST)
                return

            with get_conn() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO products (name, price, category, description, details, badge, image, stock, display_page, show_home)
                    VALUES (:name, :price, :category, :description, :details, :badge, :image, :stock, :displayPage, :showHome)
                    """,
                    cleaned,
                )
                product_id = cursor.lastrowid
                row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()

            self.send_json(row_to_product(row), status=HTTPStatus.CREATED)
            return

        if path == "/api/orders":
            if not self.require_customer():
                return
            payload = parse_body(self)
            cleaned, error = validate_order_payload(payload)
            if error:
                self.send_json({"error": error}, status=HTTPStatus.BAD_REQUEST)
                return

            user_id = self.get_customer_user_id()
            with get_conn() as conn:
                user = conn.execute("SELECT full_name, email FROM users WHERE id = ?", (int(user_id),)).fetchone()
            if not user:
                self.send_json({"error": "User account not found."}, status=HTTPStatus.UNAUTHORIZED)
                return

            try:
                with get_conn() as conn:
                    conn.execute("BEGIN IMMEDIATE")
                    resolved_items = []
                    total = 0.0

                    for item in cleaned["items"]:
                        row = conn.execute(
                            "SELECT id, name, price, stock FROM products WHERE id = ?",
                            (item["productId"],),
                        ).fetchone()
                        if not row:
                            raise ValueError(f"Product not found: {item['productId']}")
                        if row["stock"] < item["quantity"]:
                            raise ValueError(f"Insufficient stock for {row['name']}.")

                        line_total = round(row["price"] * item["quantity"], 2)
                        total += line_total
                        resolved_items.append(
                            {
                                "productId": row["id"],
                                "productName": row["name"],
                                "unitPrice": row["price"],
                                "quantity": item["quantity"],
                                "lineTotal": line_total,
                            }
                        )

                    created_at = datetime.now(timezone.utc).isoformat()
                    cursor = conn.execute(
                        """
                        INSERT INTO orders (customer_name, email, shipping_address, total_amount, status, created_at, delivery_partner, notes)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            user["full_name"],
                            user["email"],
                            cleaned["shippingAddress"],
                            round(total, 2),
                            "PENDING",
                            created_at,
                            "",
                            "",
                        ),
                    )
                    order_id = cursor.lastrowid

                    for item in resolved_items:
                        conn.execute(
                            """
                            INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity, line_total)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                order_id,
                                item["productId"],
                                item["productName"],
                                item["unitPrice"],
                                item["quantity"],
                                item["lineTotal"],
                            ),
                        )

                    conn.commit()

                self.send_json(
                    {
                        "id": order_id,
                        "status": "PENDING",
                        "totalAmount": round(total, 2),
                        "createdAt": created_at,
                    },
                    status=HTTPStatus.CREATED,
                )
            except ValueError as exc:
                self.send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            except sqlite3.Error:
                self.send_json({"error": "Could not save order."}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        self.send_json({"error": "Not found."}, status=HTTPStatus.NOT_FOUND)

    def do_PUT(self):
        path = urlparse(self.path).path
        if path.startswith("/api/orders/"):
            if not self.require_admin():
                return

            order_id = path.split("/")[-1]
            if not order_id.isdigit():
                self.send_json({"error": "Invalid order id."}, status=HTTPStatus.BAD_REQUEST)
                return

            payload = parse_body(self)
            if not isinstance(payload, dict):
                self.send_json({"error": "Payload must be a JSON object."}, status=HTTPStatus.BAD_REQUEST)
                return

            delivery_partner = str(payload.get("deliveryPartner", "")).strip()
            notes = str(payload.get("notes", "")).strip()
            requested_status = str(payload.get("status", "")).strip().upper()

            try:
                with get_conn() as conn:
                    conn.execute("BEGIN IMMEDIATE")
                    order = conn.execute("SELECT * FROM orders WHERE id = ?", (int(order_id),)).fetchone()
                    if not order:
                        self.send_json({"error": "Order not found."}, status=HTTPStatus.NOT_FOUND)
                        return

                    final_status = order["status"]
                    if requested_status in {"PENDING", "COMPLETED"}:
                        final_status = requested_status

                    # Deduct stock only when order moves to COMPLETED.
                    if order["status"] != "COMPLETED" and final_status == "COMPLETED":
                        items = conn.execute("SELECT product_id, quantity, product_name FROM order_items WHERE order_id = ?", (int(order_id),)).fetchall()
                        for item in items:
                            product = conn.execute("SELECT stock FROM products WHERE id = ?", (item["product_id"],)).fetchone()
                            if not product or product["stock"] < item["quantity"]:
                                raise ValueError(f"Insufficient stock for {item['product_name']}.")
                        for item in items:
                            conn.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (item["quantity"], item["product_id"]))

                    conn.execute(
                        """
                        UPDATE orders
                        SET delivery_partner = ?,
                            notes = ?,
                            status = ?
                        WHERE id = ?
                        """,
                        (delivery_partner, notes, final_status, int(order_id)),
                    )

                    conn.commit()
                    full_order = get_order_with_items(conn, int(order_id))
            except ValueError as exc:
                self.send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                return
            except sqlite3.Error:
                self.send_json({"error": "Could not update order."}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
                return

            self.send_json(full_order)
            return

        if not path.startswith("/api/products/"):
            self.send_json({"error": "Not found."}, status=HTTPStatus.NOT_FOUND)
            return

        if not self.require_admin():
            return

        product_id = path.split("/")[-1]
        if not product_id.isdigit():
            self.send_json({"error": "Invalid product id."}, status=HTTPStatus.BAD_REQUEST)
            return

        payload = parse_body(self)
        cleaned, error = validate_product_payload(payload, partial=False)
        if error:
            self.send_json({"error": error}, status=HTTPStatus.BAD_REQUEST)
            return

        with get_conn() as conn:
            exists = conn.execute("SELECT id FROM products WHERE id = ?", (int(product_id),)).fetchone()
            if not exists:
                self.send_json({"error": "Product not found."}, status=HTTPStatus.NOT_FOUND)
                return

            conn.execute(
                """
                UPDATE products
                SET name = :name,
                    price = :price,
                    category = :category,
                    description = :description,
                    details = :details,
                    badge = :badge,
                    image = :image,
                    stock = :stock,
                    display_page = :displayPage,
                    show_home = :showHome
                WHERE id = :id
                """,
                {**cleaned, "id": int(product_id)},
            )
            row = conn.execute("SELECT * FROM products WHERE id = ?", (int(product_id),)).fetchone()

        self.send_json(row_to_product(row))


def run():
    init_db()
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), StoreHandler)
    print(f"MoliQue backend running on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()
