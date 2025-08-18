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

# -------------------------------
# Local static products catalog
# -------------------------------
STATIC_PRODUCTS = [
  {
    "id": 1,
    "title": "Fjallraven - Foldsack No. 1 Backpack, Fits 15 Laptops",
    "price": 109.95,
    "description": "Your perfect pack for everyday use and walks in the forest. Stash your laptop (up to 15 inches) in the padded sleeve, your everyday",
    "category": "men's clothing",
    "image": "https://fakestoreapi.com/img/81fPKd-2AYL._AC_SL1500_t.png",
    "rating": {
      "rate": 3.9,
      "count": 120
    }
  },
  {
    "id": 2,
    "title": "Mens Casual Premium Slim Fit T-Shirts ",
    "price": 22.3,
    "description": "Slim-fitting style, contrast raglan long sleeve, three-button henley placket, light weight & soft fabric for breathable and comfortable wearing. And Solid stitched shirts with round neck made for durability and a great fit for casual fashion wear and diehard baseball fans. The Henley style round neckline includes a three-button placket.",
    "category": "men's clothing",
    "image": "https://fakestoreapi.com/img/71-3HjGNDUL._AC_SY879._SX._UX._SY._UY_t.png",
    "rating": {
      "rate": 4.1,
      "count": 259
    }
  },
  {
    "id": 3,
    "title": "Mens Cotton Jacket",
    "price": 55.99,
    "description": "great outerwear jackets for Spring/Autumn/Winter, suitable for many occasions, such as working, hiking, camping, mountain/rock climbing, cycling, traveling or other outdoors. Good gift choice for you or your family member. A warm hearted love to Father, husband or son in this thanksgiving or Christmas Day.",
    "category": "men's clothing",
    "image": "https://fakestoreapi.com/img/71li-ujtlUL._AC_UX679_t.png",
    "rating": {
      "rate": 4.7,
      "count": 500
    }
  },
  {
    "id": 4,
    "title": "Mens Casual Slim Fit",
    "price": 15.99,
    "description": "The color could be slightly different between on the screen and in practice. / Please note that body builds vary by person, therefore, detailed size information should be reviewed below on the product description.",
    "category": "men's clothing",
    "image": "https://fakestoreapi.com/img/71YXzeOuslL._AC_UY879_t.png",
    "rating": {
      "rate": 2.1,
      "count": 430
    }
  },
  {
    "id": 5,
    "title": "John Hardy Women's Legends Naga Gold & Silver Dragon Station Chain Bracelet",
    "price": 695,
    "description": "From our Legends Collection, the Naga was inspired by the mythical water dragon that protects the ocean's pearl. Wear facing inward to be bestowed with love and abundance, or outward for protection.",
    "category": "jewelery",
    "image": "https://fakestoreapi.com/img/71pWzhdJNwL._AC_UL640_QL65_ML3_t.png",
    "rating": {
      "rate": 4.6,
      "count": 400
    }
  },
  {
    "id": 6,
    "title": "Solid Gold Petite Micropave ",
    "price": 168,
    "description": "Satisfaction Guaranteed. Return or exchange any order within 30 days.Designed and sold by Hafeez Center in the United States. Satisfaction Guaranteed. Return or exchange any order within 30 days.",
    "category": "jewelery",
    "image": "https://fakestoreapi.com/img/61sbMiUnoGL._AC_UL640_QL65_ML3_t.png",
    "rating": {
      "rate": 3.9,
      "count": 70
    }
  },
  {
    "id": 7,
    "title": "White Gold Plated Princess",
    "price": 9.99,
    "description": "Classic Created Wedding Engagement Solitaire Diamond Promise Ring for Her. Gifts to spoil your love more for Engagement, Wedding, Anniversary, Valentine's Day...",
    "category": "jewelery",
    "image": "https://fakestoreapi.com/img/71YAIFU48IL._AC_UL640_QL65_ML3_t.png",
    "rating": {
      "rate": 3,
      "count": 400
    }
  },
  {
    "id": 8,
    "title": "Pierced Owl Rose Gold Plated Stainless Steel Double",
    "price": 10.99,
    "description": "Rose Gold Plated Double Flared Tunnel Plug Earrings. Made of 316L Stainless Steel",
    "category": "jewelery",
    "image": "https://fakestoreapi.com/img/51UDEzMJVpL._AC_UL640_QL65_ML3_t.png",
    "rating": {
      "rate": 1.9,
      "count": 100
    }
  },
  {
    "id": 9,
    "title": "WD 2TB Elements Portable External Hard Drive - USB 3.0 ",
    "price": 64,
    "description": "USB 3.0 and USB 2.0 Compatibility Fast data transfers Improve PC Performance High Capacity; Compatibility Formatted NTFS for Windows 10, Windows 8.1, Windows 7; Reformatting may be required for other operating systems; Compatibility may vary depending on user’s hardware configuration and operating system",
    "category": "electronics",
    "image": "https://fakestoreapi.com/img/61IBBVJvSDL._AC_SY879_t.png",
    "rating": {
      "rate": 3.3,
      "count": 203
    }
  },
  {
    "id": 10,
    "title": "SanDisk SSD PLUS 1TB Internal SSD - SATA III 6 Gb/s",
    "price": 109,
    "description": "Easy upgrade for faster boot up, shutdown, application load and response (As compared to 5400 RPM SATA 2.5” hard drive; Based on published specifications and internal benchmarking tests using PCMark vantage scores) Boosts burst write performance, making it ideal for typical PC workloads The perfect balance of performance and reliability Read/write speeds of up to 535MB/s/450MB/s (Based on internal testing; Performance may vary depending upon drive capacity, host device, OS and application.)",
    "category": "electronics",
    "image": "https://fakestoreapi.com/img/61U7T1koQqL._AC_SX679_t.png",
    "rating": {
      "rate": 2.9,
      "count": 470
    }
  },
  {
    "id": 11,
    "title": "Silicon Power 256GB SSD 3D NAND A55 SLC Cache Performance Boost SATA III 2.5",
    "price": 109,
    "description": "3D NAND flash are applied to deliver high transfer speeds Remarkable transfer speeds that enable faster bootup and improved overall system performance. The advanced SLC Cache Technology allows performance boost and longer lifespan 7mm slim design suitable for Ultrabooks and Ultra-slim notebooks. Supports TRIM command, Garbage Collection technology, RAID, and ECC (Error Checking & Correction) to provide the optimized performance and enhanced reliability.",
    "category": "electronics",
    "image": "https://fakestoreapi.com/img/71kWymZ+c+L._AC_SX679_t.png",
    "rating": {
      "rate": 4.8,
      "count": 319
    }
  },
  {
    "id": 12,
    "title": "WD 4TB Gaming Drive Works with Playstation 4 Portable External Hard Drive",
    "price": 114,
    "description": "Expand your PS4 gaming experience, Play anywhere Fast and easy, setup Sleek design with high capacity, 3-year manufacturer's limited warranty",
    "category": "electronics",
    "image": "https://fakestoreapi.com/img/61mtL65D4cL._AC_SX679_t.png",
    "rating": {
      "rate": 4.8,
      "count": 400
    }
  },
  {
    "id": 13,
    "title": "Acer SB220Q bi 21.5 inches Full HD (1920 x 1080) IPS Ultra-Thin",
    "price": 599,
    "description": "21. 5 inches Full HD (1920 x 1080) widescreen IPS display And Radeon free Sync technology. No compatibility for VESA Mount Refresh Rate: 75Hz - Using HDMI port Zero-frame design | ultra-thin | 4ms response time | IPS panel Aspect ratio - 16: 9. Color Supported - 16. 7 million colors. Brightness - 250 nit Tilt angle -5 degree to 15 degree. Horizontal viewing angle-178 degree. Vertical viewing angle-178 degree 75 hertz",
    "category": "electronics",
    "image": "https://fakestoreapi.com/img/81QpkIctqPL._AC_SX679_t.png",
    "rating": {
      "rate": 2.9,
      "count": 250
    }
  },
  {
    "id": 14,
    "title": "Samsung 49-Inch CHG90 144Hz Curved Gaming Monitor (LC49HG90DMNXZA) – Super Ultrawide Screen QLED ",
    "price": 999.99,
    "description": "49 INCH SUPER ULTRAWIDE 32:9 CURVED GAMING MONITOR with dual 27 inch screen side by side QUANTUM DOT (QLED) TECHNOLOGY, HDR support and factory calibration provides stunningly realistic and accurate color and contrast 144HZ HIGH REFRESH RATE and 1ms ultra fast response time work to eliminate motion blur, ghosting, and reduce input lag",
    "category": "electronics",
    "image": "https://fakestoreapi.com/img/81Zt42ioCgL._AC_SX679_t.png",
    "rating": {
      "rate": 2.2,
      "count": 140
    }
  },
  {
    "id": 15,
    "title": "BIYLACLESEN Women's 3-in-1 Snowboard Jacket Winter Coats",
    "price": 56.99,
    "description": "Note:The Jackets is US standard size, Please choose size as your usual wear Material: 100% Polyester; Detachable Liner Fabric: Warm Fleece. Detachable Functional Liner: Skin Friendly, Lightweigt and Warm.Stand Collar Liner jacket, keep you warm in cold weather. Zippered Pockets: 2 Zippered Hand Pockets, 2 Zippered Pockets on Chest (enough to keep cards or keys)and 1 Hidden Pocket Inside.Zippered Hand Pockets and Hidden Pocket keep your things secure. Humanized Design: Adjustable and Detachable Hood and Adjustable cuff to prevent the wind and water,for a comfortable fit. 3 in 1 Detachable Design provide more convenience, you can separate the coat and inner as needed, or wear it together. It is suitable for different season and help you adapt to different climates",
    "category": "women's clothing",
    "image": "https://fakestoreapi.com/img/51Y5NI-I5jL._AC_UX679_t.png",
    "rating": {
      "rate": 2.6,
      "count": 235
    }
  },
  {
    "id": 16,
    "title": "Lock and Love Women's Removable Hooded Faux Leather Moto Biker Jacket",
    "price": 29.95,
    "description": "100% POLYURETHANE(shell) 100% POLYESTER(lining) 75% POLYESTER 25% COTTON (SWEATER), Faux leather material for style and comfort / 2 pockets of front, 2-For-One Hooded denim style faux leather jacket, Button detail on waist / Detail stitching at sides, HAND WASH ONLY / DO NOT BLEACH / LINE DRY / DO NOT IRON",
    "category": "women's clothing",
    "image": "https://fakestoreapi.com/img/81XH0e8fefL._AC_UY879_t.png",
    "rating": {
      "rate": 2.9,
      "count": 340
    }
  },
  {
    "id": 17,
    "title": "Rain Jacket Women Windbreaker Striped Climbing Raincoats",
    "price": 39.99,
    "description": "Lightweight perfet for trip or casual wear---Long sleeve with hooded, adjustable drawstring waist design. Button and zipper front closure raincoat, fully stripes Lined and The Raincoat has 2 side pockets are a good size to hold all kinds of things, it covers the hips, and the hood is generous but doesn't overdo it.Attached Cotton Lined Hood with Adjustable Drawstrings give it a real styled look.",
    "category": "women's clothing",
    "image": "https://fakestoreapi.com/img/71HblAHs5xL._AC_UY879_-2t.png",
    "rating": {
      "rate": 3.8,
      "count": 679
    }
  },
  {
    "id": 18,
    "title": "MBJ Women's Solid Short Sleeve Boat Neck V ",
    "price": 9.85,
    "description": "95% RAYON 5% SPANDEX, Made in USA or Imported, Do Not Bleach, Lightweight fabric with great stretch for comfort, Ribbed on sleeves and neckline / Double stitching on bottom hem",
    "category": "women's clothing",
    "image": "https://fakestoreapi.com/img/71z3kpMAYsL._AC_UY879_t.png",
    "rating": {
      "rate": 4.7,
      "count": 130
    }
  },
  {
    "id": 19,
    "title": "Opna Women's Short Sleeve Moisture",
    "price": 7.95,
    "description": "100% Polyester, Machine wash, 100% cationic polyester interlock, Machine Wash & Pre Shrunk for a Great Fit, Lightweight, roomy and highly breathable with moisture wicking fabric which helps to keep moisture away, Soft Lightweight Fabric with comfortable V-neck collar and a slimmer fit, delivers a sleek, more feminine silhouette and Added Comfort",
    "category": "women's clothing",
    "image": "https://fakestoreapi.com/img/51eg55uWmdL._AC_UX679_t.png",
    "rating": {
      "rate": 4.5,
      "count": 146
    }
  },
  {
    "id": 20,
    "title": "DANVOUY Womens T Shirt Casual Cotton Short",
    "price": 12.99,
    "description": "95%Cotton,5%Spandex, Features: Casual, Short Sleeve, Letter Print,V-Neck,Fashion Tees, The fabric is soft and has some stretch., Occasion: Casual/Office/Beach/School/Home/Street. Season: Spring,Summer,Autumn,Winter.",
    "category": "women's clothing",
    "image": "https://fakestoreapi.com/img/61pHAEJ4NML._AC_UX679_t.png",
    "rating": {
      "rate": 3.6,
      "count": 145
    }
  }
]

app = Flask(__name__)
app.config.from_object(Config)
mail = Mail(app)

# --- tiny cache to avoid repeated list processing ---
_cache = {"products": None, "ts": 0}
CACHE_TTL = app.config.get("FAKESTORE_CACHE_TTL", 60)


# -------------------------------
# Product fetchers (local only)
# -------------------------------
def fetch_products():
    """Return the static product list with caching, no network calls."""
    global _cache
    now = time.time()
    if _cache["products"] and (now - _cache["ts"] < CACHE_TTL):
        return _cache["products"]

    data = STATIC_PRODUCTS or []
    _cache = {"products": data, "ts": now}
    if not data:
        flash("No products available.", "error")
    return data


def fetch_product(pid):
    """Find a product by id from static products (check cache first)."""
    products = _cache["products"] or STATIC_PRODUCTS or []
    for p in products:
        if int(p.get("id", -1)) == int(pid):
            return p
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
