
# -*- coding: utf-8 -*-
"""
Zathu Market - Flask application
Python 3.8 compatible.

Existing database is preserved and migrated additively.

Environment variables:
ZATHU_GMAIL
ZATHU_GMAIL_APP_PASSWORD
ZATHU_SECRET_KEY
ZATHU_ADMIN_PASSWORD
"""

from flask import Flask, jsonify, send_file, request, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, timedelta
from email.message import EmailMessage
import smtplib
import secrets
import sqlite3
import os
import uuid
import math
import html
import hmac

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "zathu_market.db")

app.secret_key = os.environ.get(
    "ZATHU_SECRET_KEY",
    "change-this-secret-before-deployment"
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = bool(os.environ.get("RENDER"))

SERVICE_FEE_RATE = 0.03
DELIVERY_FEE = 5000

PAYMENT_METHODS = (
    "Airtel Money",
    "TNM Mpamba",
    "Cash on collection",
    "Cash on delivery"
)


# ---------------------------------------------------------
# DATABASE
# ---------------------------------------------------------

def get_connection():
    connection = sqlite3.connect(DATABASE, timeout=20)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 20000")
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

        product_columns = {
            row["name"] for row in
            connection.execute("PRAGMA table_info(products)").fetchall()
        }

        if "seller_id" not in product_columns:
            connection.execute(
                "ALTER TABLE products ADD COLUMN seller_id INTEGER"
            )

        if "category" not in product_columns:
            connection.execute("""
                ALTER TABLE products
                ADD COLUMN category TEXT NOT NULL DEFAULT 'Other'
            """)

        order_columns = {
            row["name"] for row in
            connection.execute("PRAGMA table_info(orders)").fetchall()
        }

        if "created_at" not in order_columns:
            connection.execute(
                "ALTER TABLE orders ADD COLUMN created_at TEXT"
            )

        # Existing orders had stock deducted when they were created.
        # Therefore existing rows are marked as already reserved.
        if "payment_method" not in order_columns:
            connection.execute("""
                ALTER TABLE orders
                ADD COLUMN payment_method TEXT NOT NULL
                DEFAULT 'Existing order'
            """)

        if "payment_reference" not in order_columns:
            connection.execute("""
                ALTER TABLE orders
                ADD COLUMN payment_reference TEXT
            """)

        if "payment_status" not in order_columns:
            connection.execute("""
                ALTER TABLE orders
                ADD COLUMN payment_status TEXT NOT NULL
                DEFAULT 'Existing order - review manually'
            """)

        if "stock_reserved" not in order_columns:
            connection.execute("""
                ALTER TABLE orders
                ADD COLUMN stock_reserved INTEGER NOT NULL DEFAULT 1
            """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_products_seller
            ON products(seller_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_orders_product
            ON orders(product_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_orders_status
            ON orders(status)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_orders_payment_status
            ON orders(payment_status)
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def json_error(message, status=400):
    return jsonify({"error": message}), status


def valid_price(value):
    try:
        price = float(value)
        if not math.isfinite(price) or price < 0:
            return None
        return round(price, 2)
    except (TypeError, ValueError):
        return None


def valid_quantity(value):
    try:
        quantity = int(value)
        if quantity < 0:
            return None
        return quantity
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------
# ACCESS PROTECTION
# ---------------------------------------------------------

def seller_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("seller_id"):
            if request.path.startswith("/api/"):
                return json_error("Please log in as a seller.", 401)
            return redirect(url_for("seller_login"))
        return function(*args, **kwargs)
    return wrapper


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            if request.path.startswith("/api/"):
                return json_error("Administrator login required.", 401)
            return redirect(url_for("admin_login"))
        return function(*args, **kwargs)
    return wrapper


# ---------------------------------------------------------
# ADMIN LOGIN
# ---------------------------------------------------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    admin_password = os.environ.get("ZATHU_ADMIN_PASSWORD", "")

    if request.method == "POST":
        if not admin_password:
            return (
                "Administrator password is not configured. "
                "Set ZATHU_ADMIN_PASSWORD in Windows and restart Flask.",
                503
            )

        password = request.form.get("password", "")

        if not hmac.compare_digest(password, admin_password):
            return "Incorrect administrator password.", 401

        session.clear()
        session["admin_logged_in"] = True
        return redirect(url_for("admin_dashboard"))

    warning = ""
    if not admin_password:
        warning = (
            "<p style='background:#fff3cd;padding:12px'>"
            "Administrator password is not configured.</p>"
        )

    return """
    <!DOCTYPE html>
    <html><head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Zathu Market Admin Login</title>
    <style>
    body{font-family:Arial;background:#eef7f0;padding:25px}
    .box{max-width:400px;margin:65px auto;background:white;padding:30px;
    border-radius:15px;box-shadow:0 5px 25px #0001}
    input{box-sizing:border-box;width:100%;padding:13px;margin:12px 0;
    border:1px solid #ddd;border-radius:7px}
    button{width:100%;padding:14px;background:#087a3d;color:white;
    border:0;border-radius:7px;font-weight:bold;cursor:pointer}
    a{color:#087a3d}
    </style></head><body><div class="box">
    <h2>Zathu Market Admin</h2>
    <p>Sign in to manage the marketplace.</p>
    """ + warning + """
    <form method="POST">
    <label>Administrator password</label>
    <input type="password" name="password" required>
    <button type="submit">Log in</button>
    </form>
    <p><a href="/">Back to marketplace</a></p>
    </div></body></html>
    """


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("admin_login"))


# ---------------------------------------------------------
# EMAIL VERIFICATION
# ---------------------------------------------------------

def send_verification_email(email, full_name, token):
    gmail_address = os.environ.get("ZATHU_GMAIL", "").strip()
    app_password = os.environ.get(
        "ZATHU_GMAIL_APP_PASSWORD", ""
    ).replace(" ", "").strip()

    if not gmail_address or not app_password:
        raise RuntimeError("Gmail settings are missing.")

    verification_link = (
        request.url_root.rstrip("/") + "/verify-email/" + token
    )

    message = EmailMessage()
    message["Subject"] = "Verify your Zathu Market account"
    message["From"] = gmail_address
    message["To"] = email

    message.set_content(
        "Hello " + full_name + ",\n\n"
        "Thank you for registering as a seller on Zathu Market.\n\n"
        "Open this link to verify your email address:\n"
        + verification_link
        + "\n\nThis link expires after 24 hours.\n\nZathu Market"
    )

    errors = []

    try:
        with smtplib.SMTP_SSL(
            "smtp.gmail.com", 465, timeout=25
        ) as server:
            server.ehlo()
            server.login(gmail_address, app_password)
            server.send_message(message)
            app.logger.info("Verification email sent using port 465")
            return
    except Exception as exc:
        errors.append("Port 465: " + str(exc))
        app.logger.warning("Gmail port 465 failed: %s", exc)

    try:
        with smtplib.SMTP(
            "smtp.gmail.com", 587, timeout=25
        ) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(gmail_address, app_password)
            server.send_message(message)
            app.logger.info("Verification email sent using port 587")
            return
    except Exception as exc:
        errors.append("Port 587: " + str(exc))
        app.logger.warning("Gmail port 587 failed: %s", exc)

    raise RuntimeError("Gmail could not send: " + " | ".join(errors))


def local_development_verification_link(token):
    if app.debug and request.remote_addr in ("127.0.0.1", "::1"):
        return request.url_root.rstrip("/") + "/verify-email/" + token
    return None


# ---------------------------------------------------------
# CUSTOMER HOMEPAGE AND PRODUCTS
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
            SELECT id, name, price, quantity, category
            FROM products
            WHERE quantity >= 0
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

        if len(full_name) > 120 or len(email) > 254:
            return "Some registration details are too long.", 400

        token = secrets.token_urlsafe(32)
        expiry = (
            datetime.utcnow() + timedelta(hours=24)
        ).isoformat()

        connection = get_connection()
        try:
            existing = connection.execute(
                "SELECT id FROM sellers WHERE email = ?", (email,)
            ).fetchone()

            if existing:
                return (
                    "An account with this email already exists. "
                    "Try logging in or resending verification.",
                    409
                )

            connection.execute("""
                INSERT INTO sellers (
                    full_name,email,phone,password_hash,email_verified,
                    verification_token,token_expiry,status,created_at
                )
                VALUES (?,?,?,?,0,?,?, 'Pending',?)
            """, (
                full_name, email, phone,
                generate_password_hash(password),
                token, expiry, datetime.utcnow().isoformat()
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
            local_link = local_development_verification_link(token)

            if local_link:
                return (
                    "<h2>Seller account created</h2>"
                    "<p>Gmail could not send the email. "
                    "For local testing, use this link:</p><p><a href='"
                    + html.escape(local_link, quote=True)
                    + "'>Verify this seller email</a></p>"
                )

            return (
                "Your account was created, but the verification "
                "email could not be sent. Try resending later.",
                500
            )

        return """
        <h2>Registration successful!</h2>
        <p>We have sent a verification link to your email.</p>
        <p>Check your inbox and Spam folder.</p>
        <p><a href="/seller/login">Go to seller login</a></p>
        """

    return """
    <!DOCTYPE html><html><head>
    <title>Zathu Market - Seller Registration</title>
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>
    body{font-family:Arial;background:#eef7f0;margin:0;padding:25px}
    .box{max-width:430px;margin:35px auto;background:white;padding:28px;
    border-radius:15px;box-shadow:0 5px 25px #0001}
    input{box-sizing:border-box;width:100%;padding:13px;margin:8px 0 15px;
    border:1px solid #ddd;border-radius:7px}
    button{width:100%;padding:14px;background:#16834f;color:white;
    border:0;border-radius:7px;font-weight:bold;cursor:pointer}
    a{color:#16834f}
    </style></head><body><div class="box">
    <h2>Become a Zathu Market Seller</h2>
    <p>Create your seller account.</p>
    <form method="POST">
    <label>Full name</label><input name="full_name" maxlength="120" required>
    <label>Email address</label><input type="email" name="email" required>
    <label>Phone number</label><input name="phone" required>
    <label>Password (minimum 8 characters)</label>
    <input type="password" name="password" minlength="8" required>
    <button type="submit">Register as seller</button>
    </form>
    <p>Already registered? <a href="/seller/login">Log in</a></p>
    <p><a href="/">Back to marketplace</a></p>
    </div></body></html>
    """


# ---------------------------------------------------------
# RESEND VERIFICATION
# ---------------------------------------------------------

@app.route("/seller/resend-verification", methods=["GET", "POST"])
def seller_resend_verification():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if not email:
            return "Please enter your email address.", 400

        connection = get_connection()
        try:
            seller = connection.execute("""
                SELECT id,full_name,email_verified
                FROM sellers WHERE email=?
            """, (email,)).fetchone()

            if seller is None:
                return """
                <h2>Request received</h2>
                <p>If an account exists and needs verification,
                a new link will be sent.</p>
                <p><a href="/seller/login">Back to login</a></p>
                """

            if seller["email_verified"]:
                return (
                    "<h2>Your email is already verified.</h2>"
                    "<a href='/seller/login'>Go to seller login</a>"
                )

            token = secrets.token_urlsafe(32)
            expiry = (
                datetime.utcnow() + timedelta(hours=24)
            ).isoformat()

            connection.execute("""
                UPDATE sellers
                SET verification_token=?,token_expiry=?
                WHERE id=? AND email_verified=0
            """, (token, expiry, seller["id"]))
            connection.commit()
            full_name = seller["full_name"]

        except sqlite3.Error:
            connection.rollback()
            app.logger.exception("Could not prepare verification resend")
            return "Could not prepare a new link.", 500
        finally:
            connection.close()

        try:
            send_verification_email(email, full_name, token)
        except Exception:
            app.logger.exception("Resend verification email failed")
            local_link = local_development_verification_link(token)
            if local_link:
                return (
                    "<h2>Gmail could not send the email</h2>"
                    "<p>For local testing only:</p><p><a href='"
                    + html.escape(local_link, quote=True)
                    + "'>Verify your seller email</a></p>"
                )
            return "The verification email could not be sent.", 500

        return (
            "<h2>Verification email sent</h2>"
            "<p>Check your inbox and Spam folder.</p>"
            "<a href='/seller/login'>Go to seller login</a>"
        )

    return """
    <!DOCTYPE html><html><head>
    <title>Resend Verification - Zathu Market</title>
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>
    body{font-family:Arial;background:#eef7f0;padding:25px}
    .box{max-width:420px;margin:50px auto;padding:28px;background:white;
    border-radius:15px}
    input{box-sizing:border-box;width:100%;padding:13px;margin:10px 0 17px;
    border:1px solid #ddd;border-radius:7px}
    button{width:100%;padding:14px;background:#16834f;color:white;
    border:0;border-radius:7px;cursor:pointer}
    a{color:#16834f}
    </style></head><body><div class="box">
    <h2>Resend verification email</h2>
    <form method="POST">
    <label>Email address</label><input type="email" name="email" required>
    <button type="submit">Send a new link</button>
    </form>
    <p><a href="/seller/login">Back to seller login</a></p>
    </div></body></html>
    """


# ---------------------------------------------------------
# VERIFY EMAIL
# ---------------------------------------------------------

@app.route("/verify-email/<token>")
def verify_email(token):
    connection = get_connection()
    try:
        seller = connection.execute("""
            SELECT id,token_expiry FROM sellers
            WHERE verification_token=? AND email_verified=0
        """, (token,)).fetchone()

        if seller is None:
            return "This verification link is invalid or already used.", 400

        if not seller["token_expiry"]:
            return "This verification link has expired.", 400

        expiry = datetime.fromisoformat(seller["token_expiry"])
        if datetime.utcnow() > expiry:
            return "This verification link has expired. Request a new link.", 400

        connection.execute("""
            UPDATE sellers
            SET email_verified=1,verification_token=NULL,token_expiry=NULL
            WHERE id=?
        """, (seller["id"],))
        connection.commit()

        return """
        <h2>Email verified successfully!</h2>
        <p>Your email address has been confirmed.</p>
        <p>Your seller account is awaiting admin approval.</p>
        <p><a href="/seller/login">Go to seller login</a></p>
        """

    except (sqlite3.Error, ValueError):
        connection.rollback()
        app.logger.exception("Email verification failed")
        return "Could not verify this email.", 500
    finally:
        connection.close()


# ---------------------------------------------------------
# SELLER LOGIN AND DASHBOARD
# ---------------------------------------------------------

@app.route("/seller/login", methods=["GET", "POST"])
def seller_login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_connection()
        try:
            seller = connection.execute(
                "SELECT * FROM sellers WHERE email=?", (email,)
            ).fetchone()
        finally:
            connection.close()

        if seller is None or not check_password_hash(
            seller["password_hash"], password
        ):
            return "Incorrect email or password.", 401

        if not seller["email_verified"]:
            return (
                "Please verify your email before logging in. "
                "<a href='/seller/resend-verification'>Resend verification</a>",
                403
            )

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
    <!DOCTYPE html><html><head>
    <title>Zathu Market Seller Login</title>
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>
    body{font-family:Arial;background:#eef7f0;padding:25px}
    .box{max-width:400px;margin:50px auto;padding:28px;background:white;
    border-radius:15px}
    input{box-sizing:border-box;width:100%;padding:13px;margin:10px 0 17px;
    border:1px solid #ddd;border-radius:7px}
    button{width:100%;padding:14px;background:#16834f;color:white;
    border:0;border-radius:7px;cursor:pointer}
    a{color:#16834f}
    </style></head><body><div class="box">
    <h2>Seller Login</h2><form method="POST">
    <label>Email address</label><input type="email" name="email" required>
    <label>Password</label><input type="password" name="password" required>
    <button type="submit">Log in</button></form>
    <p><a href="/seller/register">Create seller account</a></p>
    <p><a href="/seller/resend-verification">Resend verification email</a></p>
    <p><a href="/">Back to marketplace</a></p>
    </div></body></html>
    """


@app.route("/seller/dashboard")
@seller_required
def seller_dashboard():
    seller_name = html.escape(str(session.get("seller_name", "Seller")))

    return """
    <!DOCTYPE html><html><head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Zathu Market Seller Dashboard</title>
    <style>
    body{font-family:Arial;background:#f1f7f3;margin:0;padding:25px}
    .container{max-width:1000px;margin:auto}
    .panel{background:white;padding:22px;margin:18px 0;border-radius:13px}
    input,select{box-sizing:border-box;width:100%;padding:12px;margin:7px 0 15px;
    border:1px solid #ddd;border-radius:7px}
    button{padding:11px 17px;background:#16834f;color:white;border:0;
    border-radius:7px;cursor:pointer}
    .delete{background:#bd4242}
    table{width:100%;border-collapse:collapse;min-width:650px}
    td,th{padding:11px;border-bottom:1px solid #eee;text-align:left}
    .table-wrap{overflow-x:auto}
    a{color:#087a3d}
    </style></head><body><div class="container">
    <h1>Zathu Market Seller Dashboard</h1>
    <p>Welcome, """ + seller_name + """!</p>
    <div class="panel"><h2>Add a product</h2>
    <form id="product-form">
    <label>Product name</label><input id="name" maxlength="120" required>
    <label>Category</label><select id="category">
    <option>Seeds</option><option>Fertilizers</option>
    <option>Farm Equipment</option><option>Poultry Supplies</option>
    <option>Livestock</option><option>Crops</option><option>Other</option>
    </select>
    <label>Price (MWK)</label><input id="price" type="number" min="0" step="0.01" required>
    <label>Available quantity</label><input id="quantity" type="number" min="0" required>
    <button type="submit">Add product</button></form>
    <p id="message"></p></div>
    <div class="panel"><h2>My products</h2><div class="table-wrap">
    <table><thead><tr><th>Product</th><th>Category</th><th>Price</th>
    <th>Stock</th><th>Action</th></tr></thead>
    <tbody id="products"><tr><td colspan="5">Loading...</td></tr></tbody>
    </table></div></div>
    <div class="panel"><h2>Orders for my products</h2><div class="table-wrap">
    <table><thead><tr><th>Reference</th><th>Buyer</th><th>Phone</th>
    <th>Product</th><th>Quantity</th><th>Total</th><th>Status</th>
    </tr></thead><tbody id="orders"></tbody></table></div></div>
    <p><a href="/">View marketplace</a></p>
    <form action="/seller/logout" method="POST"><button>Log out</button></form>
    </div>
    <script>
    function esc(v){return String(v).replace(/[&<>"']/g,c=>({
    '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
    }[c]));}
    async function loadProducts(){
      const r=await fetch('/api/seller/products');const d=await r.json();
      const b=document.getElementById('products');
      if(!r.ok){b.innerHTML='<tr><td colspan="5">Could not load products.</td></tr>';return;}
      if(!d.length){b.innerHTML='<tr><td colspan="5">No products listed yet.</td></tr>';return;}
      b.innerHTML=d.map(p=>`<tr><td>${esc(p.name)}</td><td>${esc(p.category||'Other')}</td>
      <td>MWK ${Number(p.price).toLocaleString()}</td><td>${Number(p.quantity)}</td>
      <td><button class="delete" onclick="removeProduct(${Number(p.id)})">Delete</button></td></tr>`).join('');
    }
    async function loadOrders(){
      const r=await fetch('/api/seller/orders');const d=await r.json();
      const b=document.getElementById('orders');
      if(!r.ok){b.innerHTML='<tr><td colspan="7">Could not load orders.</td></tr>';return;}
      if(!d.length){b.innerHTML='<tr><td colspan="7">No orders yet.</td></tr>';return;}
      b.innerHTML=d.map(o=>`<tr><td>${esc(o.order_reference)}</td>
      <td>${esc(o.buyer_name)}</td><td>${esc(o.buyer_phone)}</td>
      <td>${esc(o.product_name)}</td><td>${Number(o.quantity)}</td>
      <td>MWK ${Number(o.total).toLocaleString()}</td><td>${esc(o.status)}</td></tr>`).join('');
    }
    document.getElementById('product-form').addEventListener('submit',async e=>{
      e.preventDefault();
      const payload={name:document.getElementById('name').value,
      category:document.getElementById('category').value,
      price:document.getElementById('price').value,
      quantity:document.getElementById('quantity').value};
      const r=await fetch('/api/seller/products',{method:'POST',
      headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
      const d=await r.json();
      document.getElementById('message').textContent=d.message||d.error||'Request completed.';
      if(r.ok){e.target.reset();loadProducts();}
    });
    async function removeProduct(id){
      if(!confirm('Delete this product?'))return;
      const r=await fetch('/api/seller/products/'+id,{method:'DELETE'});
      const d=await r.json();document.getElementById('message').textContent=d.message||d.error;
      if(r.ok)loadProducts();
    }
    loadProducts();loadOrders();
    </script></body></html>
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
            SELECT id,name,price,quantity,category
            FROM products WHERE seller_id=? ORDER BY id DESC
        """, (session["seller_id"],)).fetchall()
        return jsonify([dict(row) for row in rows])
    finally:
        connection.close()


@app.route("/api/seller/products", methods=["POST"])
@seller_required
def seller_add_product():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "Other")).strip()
    price = valid_price(data.get("price"))
    quantity = valid_quantity(data.get("quantity"))

    if not name or len(name) > 120:
        return json_error("Enter a valid product name.")
    if price is None or quantity is None:
        return json_error("Enter a valid price and quantity.")

    allowed = (
        "Seeds", "Fertilizers", "Farm Equipment",
        "Poultry Supplies", "Livestock", "Crops", "Other"
    )
    if category not in allowed:
        category = "Other"

    connection = get_connection()
    try:
        cursor = connection.execute("""
            INSERT INTO products(name,price,quantity,seller_id,category)
            VALUES(?,?,?,?,?)
        """, (name, price, quantity, session["seller_id"], category))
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
            SELECT 1 FROM orders WHERE product_id=? LIMIT 1
        """, (product_id,)).fetchone()

        if used:
            return json_error(
                "This product has order history. Set its stock to zero instead.",
                409
            )

        cursor = connection.execute("""
            DELETE FROM products WHERE id=? AND seller_id=?
        """, (product_id, session["seller_id"]))
        connection.commit()

        if cursor.rowcount == 0:
            return json_error("Product not found.", 404)

        return jsonify({"message": "Product deleted successfully."})
    except sqlite3.Error:
        connection.rollback()
        app.logger.exception("Seller product deletion failed")
        return json_error("Could not delete product.", 500)
    finally:
        connection.close()


# ---------------------------------------------------------
# SELLER ORDERS API
# ---------------------------------------------------------

@app.route("/api/seller/orders", methods=["GET"])
@seller_required
def seller_orders():
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT o.id,o.order_reference,o.buyer_name,o.buyer_phone,
            o.product_name,o.quantity,o.unit_price,o.subtotal,
            o.service_fee,o.delivery_fee,o.total,o.status,
            o.payment_method,o.payment_status,o.created_at
            FROM orders o
            INNER JOIN products p ON p.id=o.product_id
            WHERE p.seller_id=?
            ORDER BY o.id DESC
        """, (session["seller_id"],)).fetchall()
        return jsonify([dict(row) for row in rows])
    except sqlite3.Error:
        app.logger.exception("Could not load seller orders")
        return json_error("Could not load orders.", 500)
    finally:
        connection.close()


# ---------------------------------------------------------
# ADMIN SELLER APPROVAL
# ---------------------------------------------------------

@app.route("/api/admin/sellers", methods=["GET"])
@admin_required
def admin_sellers():
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT id,full_name,email,phone,email_verified,status,created_at
            FROM sellers ORDER BY id DESC
        """).fetchall()
        return jsonify([dict(row) for row in rows])
    finally:
        connection.close()


@app.route("/api/admin/sellers/<int:seller_id>/status", methods=["POST"])
@admin_required
def admin_update_seller(seller_id):
    data = request.get_json(silent=True) or {}
    status = str(data.get("status", "")).strip()

    if status not in ("Approved", "Rejected", "Pending"):
        return json_error("Invalid seller status.")

    connection = get_connection()
    try:
        cursor = connection.execute(
            "UPDATE sellers SET status=? WHERE id=?",
            (status, seller_id)
        )
        connection.commit()
        if cursor.rowcount == 0:
            return json_error("Seller not found.", 404)
        return jsonify({"message": "Seller status updated.", "status": status})
    except sqlite3.Error:
        connection.rollback()
        return json_error("Could not update seller status.", 500)
    finally:
        connection.close()


# ---------------------------------------------------------
# ADMIN PRODUCT MANAGEMENT
# ---------------------------------------------------------

@app.route("/api/admin/products", methods=["POST"])
@admin_required
def add_product():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "Other")).strip()
    price = valid_price(data.get("price"))
    quantity = valid_quantity(data.get("quantity"))

    if not name or len(name) > 120:
        return json_error("Enter a valid product name.")
    if price is None or quantity is None:
        return json_error("Enter a valid price and stock quantity.")

    allowed = (
        "Seeds", "Fertilizers", "Farm Equipment",
        "Poultry Supplies", "Livestock", "Crops", "Other"
    )
    if category not in allowed:
        category = "Other"

    connection = get_connection()
    try:
        cursor = connection.execute("""
            INSERT INTO products(name,price,quantity,category)
            VALUES(?,?,?,?)
        """, (name, price, quantity, category))
        connection.commit()
        return jsonify({
            "message": "Product added successfully.",
            "product_id": cursor.lastrowid
        }), 201
    except sqlite3.Error:
        connection.rollback()
        app.logger.exception("Admin product creation failed")
        return json_error("Could not save product.", 500)
    finally:
        connection.close()


@app.route("/api/admin/products/<int:product_id>", methods=["PUT", "DELETE"])
@admin_required
def manage_product(product_id):
    connection = get_connection()
    try:
        if request.method == "DELETE":
            used = connection.execute(
                "SELECT 1 FROM orders WHERE product_id=? LIMIT 1",
                (product_id,)
            ).fetchone()

            if used:
                return json_error(
                    "This product has order history and cannot be deleted. "
                    "Set its stock to 0 instead.",
                    409
                )

            cursor = connection.execute(
                "DELETE FROM products WHERE id=?", (product_id,)
            )
            connection.commit()
            if cursor.rowcount == 0:
                return json_error("Product not found.", 404)
            return jsonify({"message": "Product deleted successfully."})

        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        category = str(data.get("category", "Other")).strip()
        price = valid_price(data.get("price"))
        quantity = valid_quantity(data.get("quantity"))

        if not name or len(name) > 120:
            return json_error("Enter a valid product name.")
        if price is None or quantity is None:
            return json_error("Enter a valid price and stock quantity.")

        allowed = (
            "Seeds", "Fertilizers", "Farm Equipment",
            "Poultry Supplies", "Livestock", "Crops", "Other"
        )
        if category not in allowed:
            category = "Other"

        cursor = connection.execute("""
            UPDATE products
            SET name=?,price=?,quantity=?,category=?
            WHERE id=?
        """, (name, price, quantity, category, product_id))
        connection.commit()

        if cursor.rowcount == 0:
            return json_error("Product not found.", 404)

        return jsonify({"message": "Product updated successfully."})
    except sqlite3.Error:
        connection.rollback()
        app.logger.exception("Admin product management failed")
        return json_error("Could not manage product.", 500)
    finally:
        connection.close()


# ---------------------------------------------------------
# CUSTOMER ORDER CREATION
# ---------------------------------------------------------

@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}

    buyer_name = str(data.get("buyer_name", "")).strip()
    buyer_phone = str(data.get("buyer_phone", "")).strip()
    payment_method = str(data.get("payment_method", "")).strip()
    payment_reference = str(data.get("payment_reference", "")).strip()

    try:
        product_id = int(data.get("product_id"))
        quantity = int(data.get("quantity"))
        delivery_fee = int(data.get("delivery_fee", 0))
    except (TypeError, ValueError):
        return json_error("Invalid order details.")

    if not buyer_name or not buyer_phone:
        return json_error("Enter your name and phone number.")

    if len(buyer_name) > 120 or len(buyer_phone) > 40:
        return json_error("Some customer details are too long.")

    if product_id < 1 or quantity < 1:
        return json_error("Choose a valid product and quantity.")

    if delivery_fee not in (0, DELIVERY_FEE):
        return json_error("Invalid delivery option.")

    if payment_method not in PAYMENT_METHODS:
        return json_error("Choose a valid payment method.")

    if payment_method in ("Airtel Money", "TNM Mpamba"):
        if not payment_reference:
            return json_error("Enter your mobile-money transaction reference.")
        if len(payment_reference) > 100:
            return json_error("The payment reference is too long.")
    else:
        payment_reference = ""

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        product = connection.execute("""
            SELECT id,name,price,quantity
            FROM products WHERE id=?
        """, (product_id,)).fetchone()

        if product is None:
            connection.rollback()
            return json_error("Product not found.", 404)

        if product["quantity"] < quantity:
            connection.rollback()
            return json_error("Not enough stock available.")

        unit_price = float(product["price"])
        subtotal = round(unit_price * quantity, 2)
        service_fee = round(subtotal * SERVICE_FEE_RATE, 2)
        total = round(subtotal + service_fee + delivery_fee, 2)

        reference = "ZM-" + uuid.uuid4().hex[:8].upper()

        if payment_method in ("Airtel Money", "TNM Mpamba"):
            payment_status = "Pending Verification"
        else:
            payment_status = "Awaiting Cash"

        connection.execute("""
            INSERT INTO orders (
                order_reference,buyer_name,buyer_phone,product_id,
                product_name,quantity,unit_price,subtotal,service_fee,
                delivery_fee,total,status,created_at,payment_method,
                payment_reference,payment_status,stock_reserved
            )
            VALUES (?,?,?,?,?,?,?,?,?,?,?,'Pending',?,?,?,?,0)
        """, (
            reference, buyer_name, buyer_phone, product_id,
            product["name"], quantity, unit_price, subtotal,
            service_fee, delivery_fee, total,
            datetime.utcnow().isoformat(),
            payment_method, payment_reference, payment_status
        ))

        # IMPORTANT: stock is NOT deducted here.
        # It is deducted only after admin payment/cash confirmation.

        connection.commit()

        return jsonify({
            "message": "Your order has been received.",
            "order_reference": reference,
            "subtotal": subtotal,
            "service_fee": service_fee,
            "delivery_fee": delivery_fee,
            "total": total,
            "status": "Pending",
            "payment_method": payment_method,
            "payment_status": payment_status
        }), 201

    except sqlite3.Error:
        connection.rollback()
        app.logger.exception("Could not create order")
        return json_error("Could not save the order.", 500)
    finally:
        connection.close()


# ---------------------------------------------------------
# ADMIN PAYMENT VERIFICATION
# ---------------------------------------------------------

@app.route("/api/admin/orders/<int:order_id>/payment", methods=["POST"])
@admin_required
def admin_update_payment(order_id):
    data = request.get_json(silent=True) or {}
    action = str(data.get("action", "")).strip().lower()

    if action not in ("verify", "reject", "confirm_cash"):
        return json_error("Invalid payment action.")

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        order = connection.execute("""
            SELECT id,product_id,quantity,status,payment_method,
                   payment_status,stock_reserved
            FROM orders WHERE id=?
        """, (order_id,)).fetchone()

        if order is None:
            connection.rollback()
            return json_error("Order not found.", 404)

        method = order["payment_method"]
        payment_status = order["payment_status"]
        reserved = int(order["stock_reserved"] or 0)

        if order["status"] == "Cancelled":
            connection.rollback()
            return json_error("This order is cancelled. It cannot be verified.")

        if action == "verify":
            if method not in ("Airtel Money", "TNM Mpamba"):
                connection.rollback()
                return json_error(
                    "Verify is only for Airtel Money or TNM Mpamba orders."
                )

            if payment_status == "Verified":
                connection.rollback()
                return json_error("This payment has already been verified.")

            if not order["payment_status"] == "Pending Verification":
                connection.rollback()
                return json_error("This order is not awaiting mobile-money verification.")

            # Admin must first check the transaction in the actual merchant account.
            if not reserved:
                stock = connection.execute("""
                    UPDATE products
                    SET quantity=quantity-?
                    WHERE id=? AND quantity>=?
                """, (
                    order["quantity"], order["product_id"], order["quantity"]
                ))

                if stock.rowcount != 1:
                    connection.rollback()
                    return json_error(
                        "Not enough stock remains to confirm this order."
                    )

            connection.execute("""
                UPDATE orders
                SET payment_status='Verified',
                    status='Processing',
                    stock_reserved=1
                WHERE id=?
            """, (order_id,))

        elif action == "confirm_cash":
            if method not in ("Cash on collection", "Cash on delivery"):
                connection.rollback()
                return json_error(
                    "Cash confirmation is only for cash orders."
                )

            if payment_status == "Cash Received":
                connection.rollback()
                return json_error("Cash has already been confirmed.")

            if payment_status != "Awaiting Cash":
                connection.rollback()
                return json_error("This order is not awaiting cash confirmation.")

            if not reserved:
                stock = connection.execute("""
                    UPDATE products
                    SET quantity=quantity-?
                    WHERE id=? AND quantity>=?
                """, (
                    order["quantity"], order["product_id"], order["quantity"]
                ))

                if stock.rowcount != 1:
                    connection.rollback()
                    return json_error(
                        "Not enough stock remains to confirm this order."
                    )

            connection.execute("""
                UPDATE orders
                SET payment_status='Cash Received',
                    status='Processing',
                    stock_reserved=1
                WHERE id=?
            """, (order_id,))

        elif action == "reject":
            if payment_status not in (
                "Pending Verification", "Awaiting Cash"
            ):
                connection.rollback()
                return json_error(
                    "Only unconfirmed payments can be rejected."
                )

            connection.execute("""
                UPDATE orders
                SET payment_status='Rejected',
                    status='Cancelled'
                WHERE id=?
            """, (order_id,))

        connection.commit()

        return jsonify({
            "message": "Payment record updated successfully.",
            "action": action
        })

    except sqlite3.Error:
        connection.rollback()
        app.logger.exception("Payment verification failed")
        return json_error("Could not update payment.", 500)
    finally:
        connection.close()


# ---------------------------------------------------------
# ADMIN ORDERS AND SUMMARY
# ---------------------------------------------------------

@app.route("/api/admin/orders", methods=["GET"])
@admin_required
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
@admin_required
def admin_summary():
    connection = get_connection()
    try:
        result = connection.execute("""
            SELECT
                COUNT(*) AS total_orders,
                COALESCE(SUM(CASE WHEN status='Pending' THEN 1 ELSE 0 END),0)
                    AS pending_orders,
                COALESCE(SUM(CASE WHEN status='Completed' THEN 1 ELSE 0 END),0)
                    AS completed_orders,
                COALESCE(SUM(CASE WHEN status='Completed' THEN total ELSE 0 END),0)
                    AS total_sales
            FROM orders
        """).fetchone()
        return jsonify(dict(result))
    finally:
        connection.close()


# ---------------------------------------------------------
# ADMIN ORDER STATUS
# ---------------------------------------------------------

@app.route("/api/admin/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def update_order_status(order_id):
    data = request.get_json(silent=True) or {}
    status = str(data.get("status", "")).strip()

    allowed = ("Pending", "Processing", "Completed", "Cancelled")
    if status not in allowed:
        return json_error("Invalid order status.")

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        order = connection.execute("""
            SELECT id,product_id,quantity,status,payment_method,
                   payment_status,stock_reserved
            FROM orders WHERE id=?
        """, (order_id,)).fetchone()

        if order is None:
            connection.rollback()
            return json_error("Order not found.", 404)

        old_status = order["status"]
        reserved = int(order["stock_reserved"] or 0)
        payment_status = order["payment_status"]

        # New orders cannot be processed or completed before confirmation.
        confirmed = payment_status in (
            "Verified", "Cash Received",
            "Existing order - review manually"
        )

        if status in ("Processing", "Completed") and not confirmed:
            connection.rollback()
            return json_error(
                "Payment or cash must be confirmed before processing this order."
            )

        if status == "Cancelled" and reserved:
            connection.execute("""
                UPDATE products SET quantity=quantity+?
                WHERE id=?
            """, (order["quantity"], order["product_id"]))

            connection.execute("""
                UPDATE orders SET stock_reserved=0 WHERE id=?
            """, (order_id,))

        elif old_status == "Cancelled" and status != "Cancelled":
            if not confirmed:
                connection.rollback()
                return json_error(
                    "This order has no confirmed payment and cannot be reopened."
                )

            if not reserved:
                stock = connection.execute("""
                    UPDATE products SET quantity=quantity-?
                    WHERE id=? AND quantity>=?
                """, (
                    order["quantity"], order["product_id"], order["quantity"]
                ))

                if stock.rowcount != 1:
                    connection.rollback()
                    return json_error(
                        "There is not enough stock to reopen this order."
                    )

                connection.execute("""
                    UPDATE orders SET stock_reserved=1 WHERE id=?
                """, (order_id,))

        connection.execute(
            "UPDATE orders SET status=? WHERE id=?",
            (status, order_id)
        )

        connection.commit()
        return jsonify({
            "message": "Order status updated.",
            "status": status
        })

    except sqlite3.Error:
        connection.rollback()
        app.logger.exception("Order status update failed")
        return json_error("Could not update order status.", 500)
    finally:
        connection.close()


# ---------------------------------------------------------
# ADMIN PAYMENT PAGE
# ---------------------------------------------------------

@app.route("/admin/payments")
@admin_required
def admin_payments_page():
    return """
    <!DOCTYPE html><html><head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Zathu Market - Payment Verification</title>
    <style>
    body{font-family:Arial;background:#f1f6f2;margin:0;padding:20px;color:#183b2b}
    .wrap{max-width:1250px;margin:auto}
    .top{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap}
    .panel{background:white;padding:20px;border-radius:13px;margin:18px 0;
    box-shadow:0 3px 14px #0000000a}
    table{width:100%;border-collapse:collapse;min-width:1050px}
    th,td{padding:12px;border-bottom:1px solid #e8eee9;text-align:left}
    th{background:#edf6ef}
    .tablewrap{overflow-x:auto}
    button{padding:9px 12px;border:0;border-radius:6px;color:white;
    background:#087a3d;cursor:pointer;margin:2px}
    .reject{background:#b83d3d}
    .cash{background:#176c9b}
    .muted{color:#65766c}
    a{color:#087a3d}
    </style></head><body><div class="wrap">
    <div class="top"><div><h1>Payment Verification</h1>
    <p class="muted">Check mobile-money transactions in your actual merchant account
    before confirming them here.</p></div>
    <p><a href="/admin">Back to Admin Dashboard</a></p></div>
    <div class="panel"><h2>Customer orders</h2>
    <div class="tablewrap"><table>
    <thead><tr><th>Reference</th><th>Customer</th><th>Phone</th>
    <th>Product</th><th>Total</th><th>Method</th><th>Transaction reference</th>
    <th>Payment status</th><th>Order status</th><th>Action</th></tr></thead>
    <tbody id="orders"><tr><td colspan="10">Loading orders...</td></tr></tbody>
    </table></div><p id="message"></p></div>
    </div><script>
    function esc(v){return String(v==null?'':v).replace(/[&<>"']/g,c=>({
      '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
    }[c]));}
    async function load(){
      const r=await fetch('/api/admin/orders');const data=await r.json();
      const body=document.getElementById('orders');
      if(!r.ok){body.innerHTML='<tr><td colspan="10">Could not load orders. Please log in again.</td></tr>';return;}
      if(!data.length){body.innerHTML='<tr><td colspan="10">No orders yet.</td></tr>';return;}
      body.innerHTML=data.map(o=>{
        let action='';
        if(o.payment_status==='Pending Verification'){
          action=`<button onclick="act(${Number(o.id)},'verify')">Verify payment</button>
          <button class="reject" onclick="act(${Number(o.id)},'reject')">Reject</button>`;
        }else if(o.payment_status==='Awaiting Cash'){
          action=`<button class="cash" onclick="act(${Number(o.id)},'confirm_cash')">Confirm cash received</button>
          <button class="reject" onclick="act(${Number(o.id)},'reject')">Reject</button>`;
        }else{action='No action required';}
        return `<tr>
        <td>${esc(o.order_reference)}</td><td>${esc(o.buyer_name)}</td>
        <td>${esc(o.buyer_phone)}</td><td>${esc(o.product_name)}</td>
        <td>MWK ${Number(o.total).toLocaleString()}</td>
        <td>${esc(o.payment_method)}</td><td>${esc(o.payment_reference||'-')}</td>
        <td>${esc(o.payment_status)}</td><td>${esc(o.status)}</td><td>${action}</td>
        </tr>`;
      }).join('');
    }
    async function act(id,action){
      let warning='';
      if(action==='verify')warning='Have you checked this transaction in your Airtel Money or TNM merchant account?';
      if(action==='confirm_cash')warning='Have you physically received the cash?';
      if(action==='reject')warning='Are you sure you want to reject this order?';
      if(!confirm(warning))return;
      const r=await fetch('/api/admin/orders/'+id+'/payment',{
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({action:action})
      });
      const d=await r.json();
      document.getElementById('message').textContent=d.message||d.error||'Request completed.';
      if(r.ok)load();
    }
    load();
    </script></body></html>
    """


# ---------------------------------------------------------
# EXISTING ADMIN DASHBOARD
# ---------------------------------------------------------

@app.route("/admin")
@admin_required
def admin_dashboard():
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

# Gunicorn imports this module instead of running it as __main__.
# Initialise/migrate the database during import so Render also gets
# the required tables and columns before handling requests.
initialise_database()

if __name__ == "__main__":
    print("")
    print("======================================")
    print("       ZATHU MARKET IS STARTING")
    print("======================================")
    print("Customer website:       http://127.0.0.1:5000/")
    print("Admin login:            http://127.0.0.1:5000/admin/login")
    print("Admin dashboard:        http://127.0.0.1:5000/admin")
    print("Payment verification:   http://127.0.0.1:5000/admin/payments")
    print("Seller registration:    http://127.0.0.1:5000/seller/register")
    print("Seller login:           http://127.0.0.1:5000/seller/login")
    print("======================================")
    print("")

    if not os.environ.get("ZATHU_ADMIN_PASSWORD"):
        print("WARNING: ZATHU_ADMIN_PASSWORD is not configured.")

    if app.secret_key == "change-this-secret-before-deployment":
        print("WARNING: Set a private ZATHU_SECRET_KEY.")

    app.run(host="127.0.0.1", port=5000, debug=True)
