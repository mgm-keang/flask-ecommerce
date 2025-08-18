# app.py
import os
import time
import requests
from flask import Flask, render_template, session, redirect, url_for, request, flash, jsonify
from flask_mail import Mail, Message
from dotenv import load_dotenv
from config import Config

# Load .env (no-op in prod if not present)
load_dotenv()

API_BASE = "https://fakestoreapi.com"

app = Flask(__name__)
app.config.from_object(Config)
mail = Mail(app)

# --- tiny cache to avoid hammering the API ---
_cache = {"products": None, "ts": 0}
CACHE_TTL = app.config.get("FAKESTORE_CACHE_TTL", 60)


def fetch_products():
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
    except Exception:
        if _cache["products"]:
            flash("Using cached products due to network error.", "info")
            return _cache["products"]
        flash("Could not load products from API.", "error")
        return []


def fetch_product(pid):
    products = fetch_products()
    for p in products:
        if int(p.get("id", -1)) == int(pid):
            return p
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
    normalized = [
        {
            "id": p.get("id"),
            "name": p.get("title"),
            "price": float(p.get("price", 0.0)),
            "image": p.get("image"),
            "short": (p.get("description", "")[:96] + "…")
                     if p.get("description") and len(p["description"]) > 96
                     else p.get("description", "")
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


# 3) Cart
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


# ---- Telegram (upload image bytes + caption) ----
def send_telegram_order(chat_id: str, bot_token: str, order: dict):
    """
    Sends first item's image via sendPhoto (uploading bytes). Falls back to sendMessage.
    """
    if not (chat_id and bot_token):
        return False, "Missing Telegram env vars"

    # Build caption (Telegram caption limit ~1024 chars)
    lines = [
        "🛒 *New Order*",
        f"*Customer*: {order['customer']['name']}",
        f"*Email*: {order['customer']['email']}",
        f"*Phone*: {order['customer']['phone']}",
        f"*Address*: {order['customer']['address']}",
        f"*Subtotal*: ${order['subtotal']:.2f}",
        "",
        "*Items:*"
    ]
    for it in order.get("items", []):
        lines.append(f"• {it['name']} x{it['qty']} — ${it['line_total']:.2f}")
    caption = "\n".join(lines)[:1024]

    base = f"https://api.telegram.org/bot{bot_token}"
    photo_url = next((it.get("image") for it in order.get("items", []) if it.get("image")), None)

    try:
        if photo_url:
            # Fetch the image ourselves, then upload to Telegram as multipart/form-data
            img = requests.get(photo_url, timeout=10)
            img.raise_for_status()
            content_type = img.headers.get("Content-Type", "image/jpeg")
            if not content_type.startswith("image/"):
                # If remote server returns HTML or unknown content-type, fallback to text message
                r = requests.post(f"{base}/sendMessage",
                                  json={"chat_id": chat_id, "text": caption, "parse_mode": "Markdown"},
                                  timeout=10)
            else:
                files = {"photo": ("item.jpg", img.content, content_type)}
                data = {"chat_id": chat_id, "caption": caption, "parse_mode": "Markdown"}
                r = requests.post(f"{base}/sendPhoto", data=data, files=files, timeout=15)
        else:
            r = requests.post(f"{base}/sendMessage",
                              json={"chat_id": chat_id, "text": caption, "parse_mode": "Markdown"},
                              timeout=10)

        if r.status_code != 200:
            return False, f"{r.status_code} {r.reason}: {r.text}"
        return True, "sent"
    except Exception as e:
        return False, str(e)


# ---- Email (HTML + inline first item image) ----
def send_invoice_email(mail: Mail, to_email: str, order: dict):
    if not app.config.get("MAIL_SERVER"):
        return False, "Mail not configured"

    subject = f"Your E-Shop Invoice — ${order['subtotal']:.2f}"

    # Plain text fallback
    text_lines = [
        "Thank you for your order!",
        "",
        f"Name: {order['customer']['name']}",
        f"Phone: {order['customer']['phone']}",
        f"Address: {order['customer']['address']}",
        f"Total: ${order['subtotal']:.2f}",
        "",
        "Items:"
    ] + [f"- {it['name']} x{it['qty']} — ${it['line_total']:.2f}"
         for it in order.get("items", [])]

    # HTML with inline image of first item (if any)
    first_img_cid = "item1"
    first_img_url = next((it.get("image") for it in order.get("items", []) if it.get("image")), None)
    html_items = "".join(
        f"<li>{it['name']} ×{it['qty']} — ${it['line_total']:.2f}</li>"
        for it in order.get("items", [])
    )
    img_html = f'<p><img src="cid:{first_img_cid}" width="200" alt="Item"/></p>' if first_img_url else ""

    html_body = f"""
    <h3>Thank you for your order!</h3>
    <p><strong>Name:</strong> {order['customer']['name']}<br/>
       <strong>Phone:</strong> {order['customer']['phone']}<br/>
       <strong>Address:</strong> {order['customer']['address']}<br/>
       <strong>Total:</strong> ${order['subtotal']:.2f}</p>
    {img_html}
    <p><strong>Items:</strong></p>
    <ul>{html_items}</ul>
    """

    try:
        msg = Message(subject=subject, recipients=[to_email])
        msg.body = "\n".join(text_lines)
        msg.html = html_body

        if first_img_url:
            img_resp = requests.get(first_img_url, timeout=10)
            img_resp.raise_for_status()
            content_type = img_resp.headers.get("Content-Type", "image/jpeg")
            # headers must be a dict; disposition 'inline' to show inside the email body
            msg.attach(
                filename="item1.jpg",
                content_type=content_type,
                data=img_resp.content,
                disposition="inline",
                headers={"Content-ID": f"<{first_img_cid}>"}
            )

        mail.send(msg)
        return True, "sent"
    except Exception as e:
        return False, str(e)


# 4) Checkout
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, subtotal = cart_items()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not (name and email and address):
            flash("Please fill out all fields.", "error")
            return render_template("checkout.html", items=items, subtotal=subtotal)

        order = {
            "customer": {"name": name, "email": email, "phone": phone, "address": address},
            "items": items,
            "subtotal": subtotal
        }

        # Telegram notify (owner)
        bot_token = app.config.get("TELEGRAM_BOT_TOKEN")
        chat_id = app.config.get("TELEGRAM_CHAT_ID")
        if bot_token and chat_id:
            ok, msg = send_telegram_order(chat_id, bot_token, order)
            if not ok:
                flash(f"Telegram notification failed: {msg}", "warning")
        else:
            flash("Telegram not configured (set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID).", "info")

        # Email invoice (customer)
        ok, msg = send_invoice_email(mail, email, order)
        if not ok:
            flash(f"Email failed: {msg}", "warning")

        # Clear cart and show success
        session["cart"] = {}
        flash("Order placed! Thank you.", "success")
        return render_template("checkout_success.html", order=order)

    return render_template("checkout.html", items=items, subtotal=subtotal)


@app.context_processor
def inject_cart_count():
    count = sum(get_cart().values())
    return {"cart_count": count}


# --- Health routes (quick tests) ---
@app.get("/health/telegram-photo")
def health_telegram_photo():
    bot_token = app.config.get("TELEGRAM_BOT_TOKEN")
    chat_id = app.config.get("TELEGRAM_CHAT_ID")
    img_url = "https://fakestoreapi.com/img/81fPKd-2AYL._AC_SL1500_.jpg"
    if not (bot_token and chat_id):
        return {"ok": False, "error": "Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID"}, 400

    try:
        img = requests.get(img_url, timeout=10)
        img.raise_for_status()
        ct = img.headers.get("Content-Type", "image/jpeg")
        files = {"photo": ("test.jpg", img.content, ct)}
        data = {"chat_id": chat_id, "caption": "🧪 Health check — image"}
        r = requests.post(f"https://api.telegram.org/bot{bot_token}/sendPhoto",
                          data=data, files=files, timeout=15)
        body = r.json() if r.headers.get("content-type","").startswith("application/json") else r.text
        return {"ok": r.ok, "status": r.status_code, "body": body}, (200 if r.ok else 500)
    except Exception as e:
        return {"ok": False, "error": str(e)}, 500


@app.get("/health/email-image")
def health_email_image():
    # Send a tiny test email with one image inline
    to_email = request.args.get("to") or app.config.get("MAIL_USERNAME")
    order = {
        "customer": {"name": "Health Check", "email": to_email, "phone": "", "address": ""},
        "items": [{"name": "Test Item", "qty": 1, "line_total": 9.99,
                   "image": "https://fakestoreapi.com/img/81fPKd-2AYL._AC_SL1500_.jpg"}],
        "subtotal": 9.99
    }
    ok, msg = send_invoice_email(mail, to_email, order)
    return {"ok": ok, "message": msg}, (200 if ok else 500)


if __name__ == "__main__":
    # In production, run behind a WSGI server and set FLASK_ENV=production
    app.run(debug=True)
