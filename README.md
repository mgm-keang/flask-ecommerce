# Flask E-commerce (Fake Store API)

This starter pulls products live from **https://fakestoreapi.com/products** — no local JSON needed.

Pages:
1. **Catalog** — `/catalog`
2. **Catalog details** — `/product/<id>`
3. **Cart** — `/cart` (plus POST routes: `/cart/add/<id>`, `/cart/update/<id>`, `/cart/delete/<id>`)
4. **Checkout** — `/checkout`

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export FLASK_APP=app.py
# Optional: adjust cache TTL (seconds) for API responses
export FAKESTORE_CACHE_TTL=60
python app.py  # or: flask run
```

## Notes
- Uses a tiny in-memory cache to reduce API calls. Set `FAKESTORE_CACHE_TTL` to control (default 60s).
- Cart is stored in the Flask session (signed cookie).
- This is a demo — no payments or persistence of orders.
