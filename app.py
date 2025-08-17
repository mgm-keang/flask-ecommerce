from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import os, time, requests

API_BASE = "https://fakestoreapi.com"

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")

# --- very lightweight cache to avoid hitting API too often ---
_cache = {"products": None, "ts": 0}
CACHE_TTL = int(os.environ.get("FAKESTORE_CACHE_TTL", "60"))  # seconds

def fetch_products():
    # cache the full product list for a short time
    global _cache
    now = time.time()
    if _cache["products"] and (now - _cache["ts"] < CACHE_TTL):
        return _cache["products"]
    try:
        resp = requests.get(f"{API_BASE}/products", timeout=10)
        resp.raise_for_status()
        data = resp.json()
        _cache = {"products": data, "ts": now}
        return data
    except Exception as e:
        # On error, return cached data if available, otherwise empty list
        if _cache["products"]:
            flash("Using cached products due to network error.", "info")
            return _cache["products"]
        flash("Could not load products from API.", "error")
        return []

def fetch_product(pid):
    # try to use list cache first
    products = fetch_products()
    for p in products:
        if int(p.get("id", -1)) == int(pid):
            return p
    # fallback to direct fetch
    try:
        resp = requests.get(f"{API_BASE}/products/{pid}", timeout=10)
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None

def get_cart():
    return session.setdefault("cart", {})  # { product_id: quantity }

def cart_items():
    cart = get_cart()
    items = []
    subtotal = 0.0
    for pid_str, qty in cart.items():
        pid = int(pid_str)
        prod = fetch_product(pid)
        if not prod:
            continue
        price = float(prod.get("price", 0.0))
        line_total = price * qty
        subtotal += line_total
        items.append({
            "id": pid,
            "name": prod.get("title", "Untitled"),
            "price": price,
            "qty": qty,
            "image": prod.get("image", ""),
            "line_total": line_total
        })
    return items, subtotal

@app.route("/")
def home():
    return redirect(url_for("catalog"))

# 1) Catalog
@app.route("/catalog")
def catalog():
    products = fetch_products()
    # Normalize a few fields to match templates
    normalized = [
        {
            "id": p.get("id"),
            "name": p.get("title"),
            "price": float(p.get("price", 0.0)),
            "image": p.get("image"),
            "short": (p.get("description", "")[:96] + "…") if p.get("description") and len(p["description"]) > 96 else p.get("description", "")
        }
        for p in products
    ]
    return render_template("catalog.html", products=normalized)

# 2) Catalog details
@app.route("/product/<int:pid>")
def product_detail(pid):
    p = fetch_product(pid)
    if not p:
        flash("Product not found.", "error")
        return redirect(url_for("catalog"))
    product = {
        "id": p.get("id"),
        "name": p.get("title"),
        "price": float(p.get("price", 0.0)),
        "image": p.get("image"),
        "description": p.get("description", ""),
        "category": p.get("category", ""),
        "rating": (p.get("rating") or {}).get("rate"),
        "count": (p.get("rating") or {}).get("count"),
    }
    return render_template("product_detail.html", product=product)

# 3) Add To Cart (add, update, delete)
@app.route("/cart")
def cart_view():
    items, subtotal = cart_items()
    return render_template("cart.html", items=items, subtotal=subtotal)
@app.get("/about")
def about():
    return render_template("about.html")

@app.get("/contact")
def contact():
    return render_template("contact.html")

@app.route("/cart/add/<int:pid>", methods=["POST"])
def cart_add(pid):
    # Accept any valid product id; if the product doesn't exist, show error
    prod = fetch_product(pid)
    if not prod:
        return jsonify({"ok": False, "error": "Invalid product"}), 404
    qty = int(request.form.get("qty", 1))
    cart = get_cart()
    cart[str(pid)] = cart.get(str(pid), 0) + max(1, qty)
    session.modified = True
    flash("Added to cart.", "success")
    return redirect(request.referrer or url_for("cart_view"))

@app.route("/cart/update/<int:pid>", methods=["POST"])
def cart_update(pid):
    qty = max(0, int(request.form.get("qty", 0)))
    cart = get_cart()
    if qty <= 0:
        cart.pop(str(pid), None)
        flash("Removed item.", "info")
    else:
        cart[str(pid)] = qty
        flash("Updated quantity.", "success")
    session.modified = True
    return redirect(url_for("cart_view"))

@app.route("/cart/delete/<int:pid>", methods=["POST"])
def cart_delete(pid):
    cart = get_cart()
    if str(pid) in cart:
        cart.pop(str(pid))
        session.modified = True
        flash("Deleted item.", "info")
    return redirect(url_for("cart_view"))

# 4) Checkout
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, subtotal = cart_items()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        if not (name and email and address):
            flash("Please fill out all fields.", "error")
            return render_template("checkout.html", items=items, subtotal=subtotal)
        order = {
            "customer": {"name": name, "email": email, "address": address},
            "items": items,
            "subtotal": subtotal
        }
        session["cart"] = {}
        flash("Order placed! (demo) — thank you.", "success")
        return render_template("checkout_success.html", order=order)

    return render_template("checkout.html", items=items, subtotal=subtotal)

@app.context_processor
def inject_cart_count():
    count = sum(get_cart().values())
    return {"cart_count": count}

if __name__ == "__main__":
    app.run(debug=True)
