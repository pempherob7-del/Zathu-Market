
# -*- coding: utf-8 -*-
"""
Zathu Market - Flask application
Python 3.8 compatible.

Keep these files in the same folder:
    app.py
    admin_backup.py
    index.html
    zathu_market.db

Gmail settings are read from environment variables:
    ZATHU_GMAIL
    ZATHU_GMAIL_APP_PASSWORD
    ZATHU_SECRET_KEY
"""

from flask import (
    Flask, jsonify, send_file, request, session,
    redirect, url_for
)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, timedelta
from email.message import EmailMessage
import smtplib
import secrets
import sqlite3
import os
import uuid


app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "zathu_market.db")

app.secret_key = os.environ.get(
    "ZATHU_SECRET_KEY", "change-this-secret-before-deployment"
)

GMAIL_ADDRESS = os.environ.get("ZATHU_GMAIL", "")
GMAIL_APP_PASSWORD = os.environ.get("ZATHU_GMAIL_APP_PASSWORD", "")


# ---------------------------------------------------------
# DATABASE
# ---------------------------------------------------------

def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialise_database():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price REAL NOT NULL DEFAULT 0,
                quantity INTEGER NOT NULL DEFAULT 0
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_reference TEXT UNIQUE NOT NULL,
                buyer_name TEXT NOT NULL,
                buyer_phone TEXT NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                subtotal REAL NOT NULL,
                service_fee REAL NOT NULL DEFAULT 0,
                delivery_fee REAL NOT NULL DEFAULT 0,
                total REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending'
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS sellers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                email_verified INTEGER NOT NULL DEFAULT 0,
                verification_token TEXT,
                token_expiry TEXT,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL
            )
        """)

        # Add seller_id to an existing products table safely.
        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(products)"
            ).fetchall()
        ]

        if "seller_id" not in columns:
            connection.execute(
                "ALTER TABLE products ADD COLUMN seller_id INTEGER"
            )

        connection.commit()

    finally:
        connection.close()


def json_error(message, status=400):
    return jsonify({"error": message}), status


# ---------------------------------------------------------
# EMAIL VERIFICATION
# ---------------------------------------------------------

def send_verification_email(email, full_name, token):
    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        raise RuntimeError(
            "Gmail is not configured. Set ZATHU_GMAIL and "
            "ZATHU_GMAIL_APP_PASSWORD first."
        )

    verification_link = (
        request.url_root.rstrip("/")
        + "/verify-email/"
        + token
    )

    message = EmailMessage()
    message["Subject"] = "Verify your Zathu Market account"
    message["From"] = GMAIL_ADDRESS
    message["To"] = email

    message.set_content(
        "Hello " + full_name + ",\n\n"
        "Thank you for registering as a seller on Zathu Market.\n\n"
        "Please open this link to verify your email address:\n"
        + verification_link
        + "\n\nThis link expires after 24 hours.\n\n"
        "If you did not register, you can ignore this email.\n\n"
        "Zathu Market"
    )

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.send_message(message)


# ---------------------------------------------------------
# SELLER LOGIN PROTECTION
# ---------------------------------------------------------

def seller_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("seller_id"):
            return redirect(url_for("seller_login"))
        return function(*args, **kwargs)
    return wrapper


# ---------------------------------------------------------
# CUSTOMER HOMEPAGE
# ---------------------------------------------------------

@app.route("/")
def home():
    homepage = os.path.join(BASE_DIR, "index.html")

    if not os.path.isfile(homepage):
        return "index.html was not found beside app.py.", 404

    return send_file(homepage, mimetype="text/html")


@app.route("/api/products", methods=["GET"])
def get_products():
    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT id, name, price, quantity
            FROM products
            ORDER BY id DESC
        """).fetchall()

        return jsonify([dict(row) for row in rows])

    except sqlite3.Error:
        app.logger.exception("Could not retrieve products")
        return json_error("Could not load products.", 500)

    finally:
        connection.close()


# ---------------------------------------------------------
# SELLER REGISTRATION
# ---------------------------------------------------------

@app.route("/seller/register", methods=["GET", "POST"])
def seller_register():

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not full_name or not email or not phone or not password:
            return "Please complete all fields.", 400

        if len(password) < 8:
            return "Password must contain at least 8 characters.", 400

        token = secrets.token_urlsafe(32)
        expiry = (datetime.utcnow() + timedelta(hours=24)).isoformat()

        connection = get_connection()

        try:
            existing = connection.execute(
                "SELECT id FROM sellers WHERE email = ?",
                (email,)
            ).fetchone()

            if existing:
                return "An account with this email already exists.", 409

            connection.execute("""
                INSERT INTO sellers (
                    full_name, email, phone, password_hash,
                    email_verified, verification_token,
                    token_expiry, status, created_at
                )
                VALUES (?, ?, ?, ?, 0, ?, ?, 'Pending', ?)
            """, (
                full_name,
                email,
                phone,
                generate_password_hash(password),
                token,
                expiry,
                datetime.utcnow().isoformat()
            ))

            connection.commit()

        except sqlite3.Error:
            connection.rollback()
            app.logger.exception("Seller registration failed")
            return "Could not create your account.", 500

        finally:
            connection.close()

        try:
            send_verification_email(email, full_name, token)

        except Exception:
            app.logger.exception("Verification email failed")
            return (
                "Your account was created, but the verification email "
                "could not be sent. Check the Gmail settings and try again.",
                500
            )

        return """
        <h2>Registration successful!</h2>
        <p>We have sent a verification link to your email.</p>
        <p>Open your Gmail inbox and click the link to verify your account.</p>
        """

    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Zathu Market - Seller Registration</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #eef7f0;
                margin: 0;
                padding: 25px;
            }
            .box {
                max-width: 430px;
                margin: 35px auto;
                background: white;
                padding: 28px;
                border-radius: 15px;
                box-shadow: 0 5px 25px #0001;
            }
            h2 { color: #166534; }
            input {
                width: 100%;
                box-sizing: border-box;
                padding: 13px;
                margin: 8px 0 15px;
                border: 1px solid #ddd;
                border-radius: 7px;
            }
            button {
                width: 100%;
                padding: 14px;
                background: #16834f;
                color: white;
                border: 0;
                border-radius: 7px;
                font-weight: bold;
                cursor: pointer;
            }
            a { color: #16834f; }
        </style>
    </head>
    <body>
        <div class="box">
            <h2>Become a Zathu Market Seller</h2>
            <p>Create your seller account.</p>
            <form method="POST">
                <label>Full name</label>
                <input name="full_name" required>

                <label>Email address</label>
                <input type="email" name="email" required>

                <label>Phone number</label>
                <input name="phone" required>

                <label>Password (minimum 8 characters)</label>
                <input type="password" name="password"
                       minlength="8" required>

                <button type="submit">Register as seller</button>
            </form>
            <p>Already registered? <a href="/seller/login">Log in</a></p>
            <p><a href="/">Back to marketplace</a></p>
        </div>
    </body>
    </html>
    """


# ---------------------------------------------------------
# VERIFY EMAIL
# ---------------------------------------------------------

@app.route("/verify-email/<token>")
def verify_email(token):

    connection = get_connection()

    try:
        seller = connection.execute("""
            SELECT id, token_expiry
            FROM sellers
            WHERE verification_token = ?
              AND email_verified = 0
        """, (token,)).fetchone()

        if seller is None:
            return "This verification link is invalid or has already been used.", 400

        expiry = datetime.fromisoformat(seller["token_expiry"])

        if datetime.utcnow() > expiry:
            return "This verification link has expired. Contact support for a new link.", 400

        connection.execute("""
            UPDATE sellers
            SET email_verified = 1,
                verification_token = NULL,
                token_expiry = NULL
            WHERE id = ?
        """, (seller["id"],))

        connection.commit()

        return """
        <h2>Email verified successfully!</h2>
        <p>Your email address has been confirmed.</p>
        <p>Your seller account is awaiting admin approval.</p>
        <p><a href="/seller/login">Go to seller login</a></p>
        """

    finally:
        connection.close()


# ---------------------------------------------------------
# SELLER LOGIN
# ---------------------------------------------------------

@app.route("/seller/login", methods=["GET", "POST"])
def seller_login():

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_connection()

        try:
            seller = connection.execute(
                "SELECT * FROM sellers WHERE email = ?",
                (email,)
            ).fetchone()

        finally:
            connection.close()

        if seller is None or not check_password_hash(
            seller["password_hash"], password
        ):
            return "Incorrect email or password.", 401

        if not seller["email_verified"]:
            return "Please verify your email before logging in.", 403

        if seller["status"] != "Approved":
            return (
                "Your email is verified, but your seller account "
                "is awaiting admin approval."
            ), 403

        session.clear()
        session["seller_id"] = seller["id"]
        session["seller_name"] = seller["full_name"]

        return redirect(url_for("seller_dashboard"))

    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Zathu Market Seller Login</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #eef7f0;
                padding: 25px;
            }
            .box {
                max-width: 400px;
                margin: 50px auto;
                padding: 28px;
                background: white;
                border-radius: 15px;
            }
            input {
                box-sizing: border-box;
                width: 100%;
                padding: 13px;
                margin: 10px 0 17px;
                border: 1px solid #ddd;
                border-radius: 7px;
            }
            button {
                width: 100%;
                padding: 14px;
                background: #16834f;
                color: white;
                border: 0;
                border-radius: 7px;
                cursor: pointer;
            }
        </style>
    </head>
    <body>
        <div class="box">
            <h2>Seller Login</h2>
            <form method="POST">
                <label>Email address</label>
                <input type="email" name="email" required>
                <label>Password</label>
                <input type="password" name="password" required>
                <button type="submit">Log in</button>
            </form>
            <p><a href="/seller/register">Create seller account</a></p>
            <p><a href="/">Back to marketplace</a></p>
        </div>
    </body>
    </html>
    """


# ---------------------------------------------------------
# SELLER DASHBOARD
# ---------------------------------------------------------

@app.route("/seller/dashboard")
@seller_required
def seller_dashboard():

    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Zathu Market Seller Dashboard</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #f1f7f3;
                margin: 0;
                padding: 25px;
            }
            .container {
                max-width: 850px;
                margin: auto;
            }
            .panel {
                background: white;
                padding: 22px;
                margin: 18px 0;
                border-radius: 13px;
            }
            input {
                box-sizing: border-box;
                width: 100%;
                padding: 12px;
                margin: 7px 0 15px;
                border: 1px solid #ddd;
                border-radius: 7px;
            }
            button {
                padding: 11px 17px;
                background: #16834f;
                color: white;
                border: 0;
                border-radius: 7px;
                cursor: pointer;
            }
            .delete { background: #bd4242; }
            table { width: 100%; border-collapse: collapse; }
            td, th {
                padding: 11px;
                border-bottom: 1px solid #eee;
                text-align: left;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Zathu Market Seller Dashboard</h1>
            <p>Welcome, """ + str(session.get("seller_name", "Seller")) + """!</p>

            <div class="panel">
                <h2>Add a product</h2>
                <form id="product-form">
                    <label>Product name</label>
                    <input id="name" required>

                    <label>Price (MWK)</label>
                    <input id="price" type="number" min="0"
                           step="0.01" required>

                    <label>Available quantity</label>
                    <input id="quantity" type="number" min="0"
                           step="1" required>

                    <button type="submit">Add product</button>
                </form>
                <p id="message"></p>
            </div>

            <div class="panel">
                <h2>My products</h2>
                <div style="overflow-x:auto">
                    <table>
                        <thead>
                            <tr>
                                <th>Product</th>
                                <th>Price</th>
                                <th>Stock</th>
                                <th>Action</th>
                            </tr>
                        </thead>
                        <tbody id="products">
                            <tr><td colspan="4">Loading...</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>

            <p><a href="/">View marketplace</a></p>
            <form action="/seller/logout" method="POST">
                <button type="submit">Log out</button>
            </form>
        </div>

        <script>
        async function loadProducts() {
            const response = await fetch('/api/seller/products');
            const data = await response.json();
            const body = document.getElementById('products');

            if (!response.ok) {
                body.innerHTML = '<tr><td colspan="4">Could not load products.</td></tr>';
                return;
            }

            if (!data.length) {
                body.innerHTML = '<tr><td colspan="4">You have not listed products yet.</td></tr>';
                return;
            }

            body.innerHTML = data.map(p => `
                <tr>
                    <td>${escapeHTML(p.name)}</td>
                    <td>MWK ${Number(p.price).toLocaleString()}</td>
                    <td>${p.quantity}</td>
                    <td><button class="delete" onclick="removeProduct(${p.id})">Delete</button></td>
                </tr>
            `).join('');
        }

        function escapeHTML(value) {
            return String(value).replace(/[&<>"']/g, c => ({
                '&':'&amp;', '<':'&lt;', '>':'&gt;',
                '"':'&quot;', "'":'&#39;'
            }[c]));
        }

        document.getElementById('product-form').addEventListener('submit',
            async function(event) {
                event.preventDefault();

                const payload = {
                    name: document.getElementById('name').value,
                    price: document.getElementById('price').value,
                    quantity: document.getElementById('quantity').value
                };

                const response = await fetch('/api/seller/products', {
                    method: 'POST',
                    headers: {'Content-Type':'application/json'},
                    body: JSON.stringify(payload)
                });

                const result = await response.json();
                document.getElementById('message').textContent =
                    result.message || result.error || 'Request completed.';

                if (response.ok) {
                    document.getElementById('product-form').reset();
                    loadProducts();
                }
            }
        );

        async function removeProduct(id) {
            if (!confirm('Delete this product?')) return;

            const response = await fetch('/api/seller/products/' + id, {
                method: 'DELETE'
            });

            const result = await response.json();
            document.getElementById('message').textContent =
                result.message || result.error || 'Request completed.';

            if (response.ok) loadProducts();
        }

        loadProducts();
        </script>
    </body>
    </html>
    """


@app.route("/seller/logout", methods=["POST"])
def seller_logout():
    session.clear()
    return redirect(url_for("seller_login"))


# ---------------------------------------------------------
# SELLER PRODUCT API
# ---------------------------------------------------------

@app.route("/api/seller/products", methods=["GET"])
@seller_required
def seller_products():

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT id, name, price, quantity
            FROM products
            WHERE seller_id = ?
            ORDER BY id DESC
        """, (session["seller_id"],)).fetchall()

        return jsonify([dict(row) for row in rows])

    finally:
        connection.close()


@app.route("/api/seller/products", methods=["POST"])
@seller_required
def seller_add_product():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()

    try:
        price = float(data.get("price"))
        quantity = int(data.get("quantity"))
    except (TypeError, ValueError):
        return json_error("Enter a valid price and quantity.")

    if not name or price < 0 or quantity < 0:
        return json_error("Enter valid product details.")

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO products (name, price, quantity, seller_id)
            VALUES (?, ?, ?, ?)
        """, (name, price, quantity, session["seller_id"]))

        connection.commit()

        return jsonify({
            "message": "Product added successfully.",
            "product_id": cursor.lastrowid
        }), 201

    except sqlite3.Error:
        connection.rollback()
        app.logger.exception("Seller product creation failed")
        return json_error("Could not save product.", 500)

    finally:
        connection.close()


@app.route("/api/seller/products/<int:product_id>", methods=["DELETE"])
@seller_required
def seller_delete_product(product_id):

    connection = get_connection()

    try:
        used = connection.execute("""
            SELECT 1 FROM orders
            WHERE product_id = ?
            LIMIT 1
        """, (product_id,)).fetchone()

        if used:
            return json_error(
                "This product has order history. Set its stock to zero instead.",
                409
            )

        cursor = connection.execute("""
            DELETE FROM products
            WHERE id = ? AND seller_id = ?
        """, (product_id, session["seller_id"]))

        connection.commit()

        if cursor.rowcount == 0:
            return json_error("Product not found.", 404)

        return jsonify({"message": "Product deleted successfully."})

    except sqlite3.Error:
        connection.rollback()
        return json_error("Could not delete product.", 500)

    finally:
        connection.close()


# ---------------------------------------------------------
# ADMIN SELLER APPROVAL
# ---------------------------------------------------------

@app.route("/api/admin/sellers", methods=["GET"])
def admin_sellers():

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT id, full_name, email, phone,
                   email_verified, status, created_at
            FROM sellers
            ORDER BY id DESC
        """).fetchall()

        return jsonify([dict(row) for row in rows])

    finally:
        connection.close()


@app.route("/api/admin/sellers/<int:seller_id>/status", methods=["POST"])
def admin_update_seller(seller_id):

    data = request.get_json(silent=True) or {}
    status = str(data.get("status", "")).strip()

    if status not in ("Approved", "Rejected", "Pending"):
        return json_error("Invalid seller status.")

    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE sellers
            SET status = ?
            WHERE id = ?
        """, (status, seller_id))

        connection.commit()

        if cursor.rowcount == 0:
            return json_error("Seller not found.", 404)

        return jsonify({
            "message": "Seller status updated.",
            "status": status
        })

    finally:
        connection.close()


# ---------------------------------------------------------
# ADMIN PRODUCT MANAGEMENT
# ---------------------------------------------------------

@app.route("/api/admin/products", methods=["POST"])
def add_product():

    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()

    try:
        price = float(data.get("price"))
        quantity = int(data.get("quantity"))
    except (TypeError, ValueError):
        return json_error("Enter a valid price and stock quantity.")

    if not name or price < 0 or quantity < 0:
        return json_error("Enter valid product details.")

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO products (name, price, quantity)
            VALUES (?, ?, ?)
        """, (name, price, quantity))

        connection.commit()

        return jsonify({
            "message": "Product added successfully.",
            "product_id": cursor.lastrowid
        }), 201

    except sqlite3.Error:
        connection.rollback()
        return json_error("Could not save product.", 500)

    finally:
        connection.close()


@app.route("/api/admin/products/<int:product_id>", methods=["PUT", "DELETE"])
def manage_product(product_id):

    connection = get_connection()

    try:
        if request.method == "DELETE":

            used = connection.execute(
                "SELECT 1 FROM orders WHERE product_id = ? LIMIT 1",
                (product_id,)
            ).fetchone()

            if used:
                return json_error(
                    "This product has order history and cannot be deleted. "
                    "Set its stock to 0 instead.",
                    409
                )

            cursor = connection.execute(
                "DELETE FROM products WHERE id = ?",
                (product_id,)
            )

            connection.commit()

            if cursor.rowcount == 0:
                return json_error("Product not found.", 404)

            return jsonify({"message": "Product deleted successfully."})

        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()

        try:
            price = float(data.get("price"))
            quantity = int(data.get("quantity"))
        except (TypeError, ValueError):
            return json_error("Enter a valid price and stock quantity.")

        if not name or price < 0 or quantity < 0:
            return json_error("Enter valid product details.")

        cursor = connection.execute("""
            UPDATE products
            SET name = ?, price = ?, quantity = ?
            WHERE id = ?
        """, (name, price, quantity, product_id))

        connection.commit()

        if cursor.rowcount == 0:
            return json_error("Product not found.", 404)

        return jsonify({"message": "Product updated successfully."})

    except sqlite3.Error:
        connection.rollback()
        return json_error("Could not manage product.", 500)

    finally:
        connection.close()


# ---------------------------------------------------------
# CUSTOMER ORDERS
# ---------------------------------------------------------

@app.route("/api/orders", methods=["POST"])
def create_order():

    data = request.get_json(silent=True) or {}

    buyer_name = str(data.get("buyer_name", "")).strip()
    buyer_phone = str(data.get("buyer_phone", "")).strip()

    try:
        product_id = int(data.get("product_id"))
        quantity = int(data.get("quantity"))
        delivery_fee = int(data.get("delivery_fee", 0))
    except (TypeError, ValueError):
        return json_error("Invalid order details.")

    if not buyer_name or not buyer_phone:
        return json_error("Enter your name and phone number.")

    if product_id < 1 or quantity < 1:
        return json_error("Choose a valid product and quantity.")

    if delivery_fee not in (0, 5000):
        return json_error("Invalid delivery option.")

    connection = get_connection()

    try:
        product = connection.execute("""
            SELECT id, name, price, quantity
            FROM products
            WHERE id = ?
        """, (product_id,)).fetchone()

        if product is None:
            return json_error("Product not found.", 404)

        if product["quantity"] < quantity:
            return json_error("Not enough stock available.")

        unit_price = float(product["price"])
        subtotal = unit_price * quantity
        service_fee = round(subtotal * 0.03, 2)
        total = round(subtotal + service_fee + delivery_fee, 2)

        reference = "ZM-" + uuid.uuid4().hex[:8].upper()

        connection.execute("""
            INSERT INTO orders (
                order_reference, buyer_name, buyer_phone,
                product_id, product_name, quantity, unit_price,
                subtotal, service_fee, delivery_fee, total, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending')
        """, (
            reference, buyer_name, buyer_phone,
            product_id, product["name"], quantity, unit_price,
            subtotal, service_fee, delivery_fee, total
        ))

        update = connection.execute("""
            UPDATE products
            SET quantity = quantity - ?
            WHERE id = ? AND quantity >= ?
        """, (quantity, product_id, quantity))

        if update.rowcount != 1:
            connection.rollback()
            return json_error("Stock changed. Please try again.")

        connection.commit()

        return jsonify({
            "message": "Order saved successfully.",
            "order_reference": reference,
            "total": total,
            "status": "Pending"
        }), 201

    except sqlite3.Error:
        connection.rollback()
        app.logger.exception("Could not create order")
        return json_error("Could not save the order.", 500)

    finally:
        connection.close()


# ---------------------------------------------------------
# ADMIN ORDER MANAGEMENT
# ---------------------------------------------------------

@app.route("/api/admin/orders", methods=["GET"])
def admin_orders():

    connection = get_connection()

    try:
        rows = connection.execute(
            "SELECT * FROM orders ORDER BY id DESC"
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    finally:
        connection.close()


@app.route("/api/admin/summary", methods=["GET"])
def admin_summary():

    connection = get_connection()

    try:
        result = connection.execute("""
            SELECT
                COUNT(*) AS total_orders,
                COALESCE(SUM(
                    CASE WHEN status='Pending' THEN 1 ELSE 0 END
                ), 0) AS pending_orders,
                COALESCE(SUM(
                    CASE WHEN status='Completed' THEN 1 ELSE 0 END
                ), 0) AS completed_orders,
                COALESCE(SUM(
                    CASE WHEN status='Completed' THEN total ELSE 0 END
                ), 0) AS total_sales
            FROM orders
        """).fetchone()

        return jsonify(dict(result))

    finally:
        connection.close()


@app.route("/api/admin/orders/<int:order_id>/status", methods=["POST"])
def update_order_status(order_id):

    data = request.get_json(silent=True) or {}
    status = str(data.get("status", "")).strip()

    allowed = ("Pending", "Processing", "Completed", "Cancelled")

    if status not in allowed:
        return json_error("Invalid order status.")

    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE orders
            SET status = ?
            WHERE id = ?
        """, (status, order_id))

        connection.commit()

        if cursor.rowcount == 0:
            return json_error("Order not found.", 404)

        return jsonify({
            "message": "Status updated.",
            "status": status
        })

    finally:
        connection.close()


# ---------------------------------------------------------
# EXISTING ADMIN DASHBOARD
# ---------------------------------------------------------

@app.route("/admin")
def admin_dashboard():

    # The original dashboard is kept in admin_backup.py.
    # This calls its existing HTML without rebuilding it.
    try:
        from admin_backup import admin_dashboard as original_dashboard
        return original_dashboard()
    except Exception:
        app.logger.exception("Could not load the original admin dashboard")
        return (
            "Could not load the original admin dashboard. "
            "Make sure admin_backup.py is beside app.py.",
            500
        )


# ---------------------------------------------------------
# START APPLICATION
# ---------------------------------------------------------

if __name__ == "__main__":
    initialise_database()

    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    print("Zathu Market is starting...")
    print("Customer website: http://127.0.0.1:5000/")
    print("Admin dashboard:  http://127.0.0.1:5000/admin")
    print("Seller registration: http://127.0.0.1:5000/seller/register")
    print("Seller login: http://127.0.0.1:5000/seller/login")

    app.run(host="127.0.0.1", port=5000, debug=True)
