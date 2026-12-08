
# -*- coding: utf-8 -*-
"""
Zathu Market - Admin Dashboard
This file is imported by app.py.
Do not run this file separately.
"""

def admin_dashboard():

    return r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Zathu Market | Admin Dashboard</title>

<style>
:root {
    --green: #16834f;
    --dark: #14532d;
    --light: #f3f7f4;
    --yellow: #facc15;
    --red: #dc2626;
    --text: #26332b;
    --muted: #718078;
    --white: #ffffff;
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: var(--light);
    color: var(--text);
}

.layout {
    display: flex;
    min-height: 100vh;
}

.sidebar {
    width: 245px;
    background: #123d29;
    color: white;
    padding: 25px 15px;
    position: fixed;
    top: 0;
    bottom: 0;
    left: 0;
    overflow-y: auto;
}

.logo {
    font-size: 23px;
    font-weight: bold;
    padding: 5px 12px 30px;
}

.logo span {
    color: var(--yellow);
}

.nav-label {
    color: #a8c5b4;
    font-size: 11px;
    letter-spacing: 1px;
    padding: 15px 12px 8px;
}

.nav-btn {
    display: block;
    width: 100%;
    border: 0;
    background: transparent;
    color: #e4eee8;
    text-align: left;
    padding: 13px 12px;
    margin: 4px 0;
    border-radius: 8px;
    cursor: pointer;
    font-size: 14px;
}

.nav-btn:hover,
.nav-btn.active {
    background: var(--green);
    color: white;
}

.main {
    margin-left: 245px;
    width: calc(100% - 245px);
    padding: 28px;
}

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
    margin-bottom: 28px;
    flex-wrap: wrap;
}

.topbar h1 {
    margin: 0;
    font-size: 25px;
}

.topbar p {
    color: var(--muted);
    margin: 7px 0 0;
    font-size: 13px;
}

.admin-label {
    background: #e2f3e8;
    color: var(--dark);
    padding: 10px 15px;
    border-radius: 20px;
    font-size: 13px;
    font-weight: bold;
}

.page {
    display: none;
}

.page.active {
    display: block;
}

.cards {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 16px;
    margin-bottom: 25px;
}

.stat-card {
    background: white;
    border-radius: 13px;
    padding: 20px;
    box-shadow: 0 3px 12px #00000008;
}

.stat-card p {
    color: var(--muted);
    font-size: 13px;
    margin: 0 0 12px;
}

.stat-card h2 {
    margin: 0;
    font-size: 25px;
}

.stat-card small {
    color: var(--green);
    display: block;
    margin-top: 10px;
}

.panel {
    background: white;
    border-radius: 13px;
    padding: 22px;
    margin-bottom: 22px;
    box-shadow: 0 3px 12px #00000008;
}

.panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 18px;
}

.panel-header h2 {
    margin: 0;
    font-size: 18px;
}

button {
    cursor: pointer;
    border: 0;
    border-radius: 7px;
    padding: 10px 14px;
    font-weight: bold;
}

.primary {
    background: var(--green);
    color: white;
}

.primary:hover {
    background: var(--dark);
}

.secondary {
    background: #e7eee9;
    color: var(--dark);
}

.danger {
    background: #fee2e2;
    color: #991b1b;
}

.warning {
    background: #fef3c7;
    color: #92400e;
}

table {
    width: 100%;
    border-collapse: collapse;
    min-width: 650px;
}

th, td {
    padding: 13px 12px;
    border-bottom: 1px solid #edf0ed;
    text-align: left;
    font-size: 13px;
}

th {
    color: var(--muted);
    background: #f8faf8;
    font-size: 12px;
}

.table-wrap {
    overflow-x: auto;
}

input, select {
    padding: 11px;
    border: 1px solid #dce4de;
    border-radius: 7px;
    width: 100%;
    font-size: 14px;
    background: white;
}

.search {
    max-width: 260px;
}

.form-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 14px;
    margin-bottom: 15px;
}

.form-group label {
    display: block;
    margin-bottom: 7px;
    font-size: 13px;
    font-weight: bold;
}

.badge {
    display: inline-block;
    padding: 6px 9px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: bold;
}

.pending {
    background: #fef3c7;
    color: #92400e;
}

.completed,
.approved {
    background: #dcfce7;
    color: #166534;
}

.processing {
    background: #dbeafe;
    color: #1d4ed8;
}

.cancelled,
.rejected {
    background: #fee2e2;
    color: #991b1b;
}

.message {
    margin-top: 12px;
    font-size: 13px;
}

.empty {
    text-align: center;
    color: var(--muted);
    padding: 25px;
}

.chart-area {
    display: flex;
    align-items: end;
    gap: 15px;
    height: 220px;
    padding: 20px 10px 0;
    border-bottom: 1px solid #ddd;
}

.bar-column {
    flex: 1;
    text-align: center;
    min-width: 0;
}

.bar {
    background: var(--green);
    border-radius: 7px 7px 0 0;
    width: 100%;
    min-height: 3px;
}

.bar-column small {
    display: block;
    margin-top: 8px;
    color: var(--muted);
    font-size: 11px;
}

#mobile-menu {
    display: none;
}

@media(max-width: 1050px) {
    .cards {
        grid-template-columns: repeat(2, 1fr);
    }
}

@media(max-width: 700px) {
    .sidebar {
        display: none;
        z-index: 10;
        width: 245px;
    }

    .sidebar.open {
        display: block;
    }

    .main {
        margin-left: 0;
        width: 100%;
        padding: 17px;
    }

    #mobile-menu {
        display: inline-block;
        background: var(--dark);
        color: white;
    }

    .cards {
        grid-template-columns: 1fr 1fr;
        gap: 10px;
    }

    .stat-card {
        padding: 14px;
    }

    .stat-card h2 {
        font-size: 19px;
    }

    .form-grid {
        grid-template-columns: 1fr;
    }
}
</style>
</head>

<body>

<div class="layout">

<aside class="sidebar" id="sidebar">
    <div class="logo">Zathu <span>Market</span></div>

    <div class="nav-label">MAIN MENU</div>

    <button class="nav-btn active" onclick="showPage('overview', this)">
        ? &nbsp; Overview
    </button>

    <button class="nav-btn" onclick="showPage('products', this)">
        ? &nbsp; Products & Stock
    </button>

    <button class="nav-btn" onclick="showPage('orders', this)">
        ? &nbsp; Customer Orders
    </button>

    <button class="nav-btn" onclick="showPage('sellers', this)">
        ? &nbsp; Sellers
    </button>

    <div class="nav-label">BUSINESS</div>

    <button class="nav-btn" onclick="showPage('analytics', this)">
        ? &nbsp; Sales Analytics
    </button>

    <div class="nav-label">WEBSITE</div>

    <button class="nav-btn" onclick="window.location.href='/'">
        ? &nbsp; View Marketplace
    </button>
</aside>

<main class="main">

<header class="topbar">
    <div>
        <button id="mobile-menu" onclick="toggleMenu()">?</button>
        <h1 id="page-title">Dashboard Overview</h1>
        <p>Welcome to your Zathu Market administration panel.</p>
    </div>

    <div class="admin-label">Administrator</div>
</header>


<!-- OVERVIEW -->

<section class="page active" id="overview">

    <div class="cards">

        <div class="stat-card">
            <p>Total Orders</p>
            <h2 id="total-orders">0</h2>
            <small>All customer orders</small>
        </div>

        <div class="stat-card">
            <p>Pending Orders</p>
            <h2 id="pending-orders">0</h2>
            <small>Awaiting processing</small>
        </div>

        <div class="stat-card">
            <p>Completed Orders</p>
            <h2 id="completed-orders">0</h2>
            <small>Successfully completed</small>
        </div>

        <div class="stat-card">
            <p>Total Sales</p>
            <h2 id="total-sales">MWK 0</h2>
            <small>From completed orders</small>
        </div>

    </div>

    <div class="panel">
        <div class="panel-header">
            <h2>Recent Customer Orders</h2>
            <button class="secondary" onclick="navigateTo('orders')">
                View all
            </button>
        </div>

        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>Reference</th>
                        <th>Customer</th>
                        <th>Product</th>
                        <th>Total</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody id="recent-orders">
                    <tr><td colspan="5" class="empty">Loading orders...</td></tr>
                </tbody>
            </table>
        </div>
    </div>

    <div class="panel">
        <div class="panel-header">
            <h2>Marketplace Products</h2>
            <button class="secondary" onclick="navigateTo('products')">
                Manage products
            </button>
        </div>

        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Price</th>
                        <th>Available Stock</th>
                    </tr>
                </thead>
                <tbody id="overview-products">
                    <tr><td colspan="3" class="empty">Loading products...</td></tr>
                </tbody>
            </table>
        </div>
    </div>

</section>


<!-- PRODUCTS -->

<section class="page" id="products">

    <div class="panel">

        <div class="panel-header">
            <h2>Add New Product</h2>
        </div>

        <form id="product-form">

            <div class="form-grid">

                <div class="form-group">
                    <label>Product Name</label>
                    <input id="product-name" placeholder="e.g. Maize" required>
                </div>

                <div class="form-group">
                    <label>Price (MWK)</label>
                    <input id="product-price" type="number" min="0"
                           step="0.01" required>
                </div>

                <div class="form-group">
                    <label>Available Quantity</label>
                    <input id="product-quantity" type="number" min="0"
                           step="1" required>
                </div>

            </div>

            <button class="primary" type="submit">Add Product</button>
            <button class="secondary" type="button"
                    id="cancel-edit" onclick="cancelEdit()" hidden>
                Cancel Edit
            </button>

            <p class="message" id="product-message"></p>

        </form>

    </div>


    <div class="panel">

        <div class="panel-header">
            <h2>Product Inventory</h2>
            <input class="search" id="product-search"
                   placeholder="Search products..."
                   oninput="renderProducts()">
        </div>

        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Product</th>
                        <th>Price</th>
                        <th>Stock</th>
                        <th>Actions</th>
                    </tr>
                </thead>

                <tbody id="products-table">
                    <tr><td colspan="5" class="empty">Loading products...</td></tr>
                </tbody>
            </table>
        </div>

    </div>

</section>


<!-- ORDERS -->

<section class="page" id="orders">

    <div class="panel">

        <div class="panel-header">
            <h2>Customer Orders</h2>
            <button class="secondary" onclick="loadOrders()">Refresh</button>
        </div>

        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>Reference</th>
                        <th>Customer</th>
                        <th>Phone</th>
                        <th>Product</th>
                        <th>Quantity</th>
                        <th>Total</th>
                        <th>Status</th>
                        <th>Update Status</th>
                    </tr>
                </thead>

                <tbody id="orders-table">
                    <tr><td colspan="8" class="empty">Loading orders...</td></tr>
                </tbody>
            </table>
        </div>

    </div>

</section>


<!-- SELLERS -->

<section class="page" id="sellers">

    <div class="panel">

        <div class="panel-header">
            <h2>Seller Applications</h2>
            <button class="secondary" onclick="loadSellers()">Refresh</button>
        </div>

        <p style="color:#718078;font-size:13px">
            Review seller registrations and approve or reject accounts.
        </p>

        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Phone</th>
                        <th>Email Verified</th>
                        <th>Status</th>
                        <th>Action</th>
                    </tr>
                </thead>

                <tbody id="sellers-table">
                    <tr><td colspan="6" class="empty">Loading sellers...</td></tr>
                </tbody>
            </table>
        </div>

    </div>

</section>


<!-- ANALYTICS -->

<section class="page" id="analytics">

    <div class="cards">

        <div class="stat-card">
            <p>Total Orders</p>
            <h2 id="analytics-orders">0</h2>
        </div>

        <div class="stat-card">
            <p>Completed Orders</p>
            <h2 id="analytics-completed">0</h2>
        </div>

        <div class="stat-card">
            <p>Pending Orders</p>
            <h2 id="analytics-pending">0</h2>
        </div>

        <div class="stat-card">
            <p>Completed Sales</p>
            <h2 id="analytics-sales">MWK 0</h2>
        </div>

    </div>

    <div class="panel">

        <div class="panel-header">
            <h2>Order Status Breakdown</h2>
        </div>

        <div id="status-breakdown"></div>

    </div>

    <div class="panel">

        <div class="panel-header">
            <h2>Completed Sales by Month</h2>
        </div>

        <div class="chart-area" id="sales-chart"></div>

    </div>

</section>

</main>
</div>


<script>

let products = [];
let orders = [];
let sellers = [];
let editingProductId = null;


function money(value) {
    return "MWK " + Number(value || 0).toLocaleString("en-US");
}


function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, function(c) {
        return {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        }[c];
    });
}


function showPage(page, button) {

    document.querySelectorAll(".page").forEach(function(section) {
        section.classList.remove("active");
    });

    document.querySelectorAll(".nav-btn").forEach(function(item) {
        item.classList.remove("active");
    });

    document.getElementById(page).classList.add("active");

    if (button) {
        button.classList.add("active");
    } else {
        document.querySelectorAll(".nav-btn").forEach(function(item) {
            if (item.getAttribute("onclick") &&
                item.getAttribute("onclick").includes("'" + page + "'")) {
                item.classList.add("active");
            }
        });
    }

    const titles = {
        overview: "Dashboard Overview",
        products: "Products & Stock Management",
        orders: "Customer Orders",
        sellers: "Seller Management",
        analytics: "Sales Analytics"
    };

    document.getElementById("page-title").textContent = titles[page];

    if (page === "overview") loadOverview();
    if (page === "products") loadProducts();
    if (page === "orders") loadOrders();
    if (page === "sellers") loadSellers();
    if (page === "analytics") loadAnalytics();

    document.getElementById("sidebar").classList.remove("open");
}


function navigateTo(page) {
    showPage(page, null);
}


function toggleMenu() {
    document.getElementById("sidebar").classList.toggle("open");
}


async function api(url, options = {}) {

    const response = await fetch(url, options);

    let data;

    try {
        data = await response.json();
    } catch (error) {
        data = {};
    }

    if (!response.ok) {
        throw new Error(data.error || "Something went wrong.");
    }

    return data;
}


async function loadProducts() {

    try {
        products = await api("/api/products");
        renderProducts();
        renderOverviewProducts();

    } catch (error) {
        document.getElementById("products-table").innerHTML =
            '<tr><td colspan="5" class="empty">' +
            escapeHTML(error.message) + '</td></tr>';
    }
}


function renderProducts() {

    const search = document.getElementById("product-search").value
        .toLowerCase();

    const filtered = products.filter(function(product) {
        return product.name.toLowerCase().includes(search);
    });

    const body = document.getElementById("products-table");

    if (!filtered.length) {
        body.innerHTML =
            '<tr><td colspan="5" class="empty">No products found.</td></tr>';
        return;
    }

    body.innerHTML = filtered.map(function(product) {

        return `
            <tr>
                <td>${product.id}</td>
                <td>${escapeHTML(product.name)}</td>
                <td>${money(product.price)}</td>
                <td>${product.quantity}</td>
                <td>
                    <button class="secondary"
                        onclick="editProduct(${product.id})">Edit</button>

                    <button class="danger"
                        onclick="deleteProduct(${product.id})">Delete</button>
                </td>
            </tr>
        `;

    }).join("");
}


function renderOverviewProducts() {

    const body = document.getElementById("overview-products");

    if (!products.length) {
        body.innerHTML =
            '<tr><td colspan="3" class="empty">No products available.</td></tr>';
        return;
    }

    body.innerHTML = products.slice(0, 5).map(function(product) {
        return `
            <tr>
                <td>${escapeHTML(product.name)}</td>
                <td>${money(product.price)}</td>
                <td>${product.quantity}</td>
            </tr>
        `;
    }).join("");
}


document.getElementById("product-form").addEventListener(
    "submit", async function(event) {

        event.preventDefault();

        const name = document.getElementById("product-name").value.trim();
        const price = document.getElementById("product-price").value;
        const quantity = document.getElementById("product-quantity").value;

        const payload = {
            name: name,
            price: price,
            quantity: quantity
        };

        try {

            if (editingProductId !== null) {

                await api("/api/admin/products/" + editingProductId, {
                    method: "PUT",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify(payload)
                });

                document.getElementById("product-message").textContent =
                    "Product updated successfully.";

            } else {

                await api("/api/admin/products", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify(payload)
                });

                document.getElementById("product-message").textContent =
                    "Product added successfully.";
            }

            cancelEdit();
            await loadProducts();

        } catch (error) {
            document.getElementById("product-message").textContent =
                error.message;
        }

    }
);


function editProduct(id) {

    const product = products.find(function(item) {
        return item.id === id;
    });

    if (!product) return;

    editingProductId = id;

    document.getElementById("product-name").value = product.name;
    document.getElementById("product-price").value = product.price;
    document.getElementById("product-quantity").value = product.quantity;

    document.getElementById("cancel-edit").hidden = false;

    document.getElementById("product-message").textContent =
        "Editing product #" + id;

    window.scrollTo({top: 0, behavior: "smooth"});
}


function cancelEdit() {

    editingProductId = null;

    document.getElementById("product-form").reset();
    document.getElementById("cancel-edit").hidden = true;
}


async function deleteProduct(id) {

    if (!confirm("Are you sure you want to delete this product?")) return;

    try {

        await api("/api/admin/products/" + id, {
            method: "DELETE"
        });

        await loadProducts();

        alert("Product deleted successfully.");

    } catch (error) {
        alert(error.message);
    }
}


async function loadOrders() {

    try {

        orders = await api("/api/admin/orders");

        renderOrders();

    } catch (error) {

        document.getElementById("orders-table").innerHTML =
            '<tr><td colspan="8" class="empty">' +
            escapeHTML(error.message) + '</td></tr>';

    }
}


function statusClass(status) {

    const value = String(status).toLowerCase();

    if (value === "completed" || value === "approved") return "completed";
    if (value === "processing") return "processing";
    if (value === "cancelled" || value === "rejected") return "cancelled";

    return "pending";
}


function renderOrders() {

    const body = document.getElementById("orders-table");

    if (!orders.length) {
        body.innerHTML =
            '<tr><td colspan="8" class="empty">No customer orders yet.</td></tr>';
        return;
    }

    body.innerHTML = orders.map(function(order) {

        return `
            <tr>
                <td>${escapeHTML(order.order_reference)}</td>
                <td>${escapeHTML(order.buyer_name)}</td>
                <td>${escapeHTML(order.buyer_phone)}</td>
                <td>${escapeHTML(order.product_name)}</td>
                <td>${order.quantity}</td>
                <td>${money(order.total)}</td>
                <td>
                    <span class="badge ${statusClass(order.status)}">
                        ${escapeHTML(order.status)}
                    </span>
                </td>
                <td>
                    <select onchange="updateOrderStatus(${order.id}, this.value)">
                        <option value="">Change status</option>
                        <option value="Pending">Pending</option>
                        <option value="Processing">Processing</option>
                        <option value="Completed">Completed</option>
                        <option value="Cancelled">Cancelled</option>
                    </select>
                </td>
            </tr>
        `;

    }).join("");
}


async function updateOrderStatus(id, status) {

    if (!status) return;

    try {

        await api("/api/admin/orders/" + id + "/status", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({status: status})
        });

        await loadOrders();
        await loadOverview();

        alert("Order status updated.");

    } catch (error) {
        alert(error.message);
    }
}


async function loadSellers() {

    try {

        sellers = await api("/api/admin/sellers");

        renderSellers();

    } catch (error) {

        document.getElementById("sellers-table").innerHTML =
            '<tr><td colspan="6" class="empty">' +
            escapeHTML(error.message) + '</td></tr>';

    }
}


function renderSellers() {

    const body = document.getElementById("sellers-table");

    if (!sellers.length) {
        body.innerHTML =
            '<tr><td colspan="6" class="empty">No seller applications yet.</td></tr>';
        return;
    }

    body.innerHTML = sellers.map(function(seller) {

        return `
            <tr>
                <td>${escapeHTML(seller.full_name)}</td>
                <td>${escapeHTML(seller.email)}</td>
                <td>${escapeHTML(seller.phone)}</td>
                <td>${seller.email_verified ? "Verified" : "Not verified"}</td>
                <td>
                    <span class="badge ${statusClass(seller.status)}">
                        ${escapeHTML(seller.status)}
                    </span>
                </td>
                <td>
                    <button class="primary"
                        onclick="changeSellerStatus(${seller.id}, 'Approved')">
                        Approve
                    </button>

                    <button class="danger"
                        onclick="changeSellerStatus(${seller.id}, 'Rejected')">
                        Reject
                    </button>
                </td>
            </tr>
        `;

    }).join("");
}


async function changeSellerStatus(id, status) {

    if (!confirm("Change this seller's status to " + status + "?")) return;

    try {

        await api("/api/admin/sellers/" + id + "/status", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({status: status})
        });

        await loadSellers();

        alert("Seller status updated.");

    } catch (error) {
        alert(error.message);
    }
}


async function loadOverview() {

    try {

        const summary = await api("/api/admin/summary");

        document.getElementById("total-orders").textContent =
            summary.total_orders;

        document.getElementById("pending-orders").textContent =
            summary.pending_orders;

        document.getElementById("completed-orders").textContent =
            summary.completed_orders;

        document.getElementById("total-sales").textContent =
            money(summary.total_sales);

        await loadOrders();
        await loadProducts();

        const body = document.getElementById("recent-orders");

        if (!orders.length) {
            body.innerHTML =
                '<tr><td colspan="5" class="empty">No orders yet.</td></tr>';
        } else {

            body.innerHTML = orders.slice(0, 5).map(function(order) {

                return `
                    <tr>
                        <td>${escapeHTML(order.order_reference)}</td>
                        <td>${escapeHTML(order.buyer_name)}</td>
                        <td>${escapeHTML(order.product_name)}</td>
                        <td>${money(order.total)}</td>
                        <td>
                            <span class="badge ${statusClass(order.status)}">
                                ${escapeHTML(order.status)}
                            </span>
                        </td>
                    </tr>
                `;

            }).join("");
        }

    } catch (error) {
        console.error(error);
    }
}


async function loadAnalytics() {

    try {

        const summary = await api("/api/admin/summary");

        document.getElementById("analytics-orders").textContent =
            summary.total_orders;

        document.getElementById("analytics-completed").textContent =
            summary.completed_orders;

        document.getElementById("analytics-pending").textContent =
            summary.pending_orders;

        document.getElementById("analytics-sales").textContent =
            money(summary.total_sales);

        orders = await api("/api/admin/orders");

        const counts = {
            Pending: 0,
            Processing: 0,
            Completed: 0,
            Cancelled: 0
        };

        orders.forEach(function(order) {
            if (counts[order.status] !== undefined) {
                counts[order.status]++;
            }
        });

        const total = Math.max(orders.length, 1);

        document.getElementById("status-breakdown").innerHTML =
            Object.keys(counts).map(function(status) {

                const percentage = counts[status] / total * 100;

                return `
                    <p style="font-size:13px;margin:15px 0 5px">
                        ${status}: ${counts[status]}
                    </p>
                    <div style="background:#edf1ed;border-radius:20px;height:10px">
                        <div style="
                            width:${percentage}%;
                            background:#16834f;
                            height:10px;
                            border-radius:20px">
                        </div>
                    </div>
                `;

            }).join("");


        const monthly = {};

        orders.forEach(function(order) {

            if (order.status !== "Completed") return;

            const date = new Date(order.created_at || Date.now());

            const key = date.getFullYear() + "-" +
                String(date.getMonth() + 1).padStart(2, "0");

            monthly[key] = (monthly[key] || 0) + Number(order.total);
        });

        const months = Object.keys(monthly).sort().slice(-6);

        const values = months.map(function(month) {
            return monthly[month];
        });

        const maxValue = Math.max(...values, 1);

        document.getElementById("sales-chart").innerHTML =
            months.length ? months.map(function(month) {

                const height = monthly[month] / maxValue * 160;

                return `
                    <div class="bar-column">
                        <div class="bar" style="height:${height}px"
                             title="${money(monthly[month])}"></div>
                        <small>${month}</small>
                    </div>
                `;

            }).join("") :
            '<p class="empty">No completed sales to display yet.</p>';

    } catch (error) {
        console.error(error);
    }
}


// Initial dashboard loading
loadOverview();

</script>

</body>
</html>
"""
