# Order API — Django implementation of the remediation plan

A working Django + Django REST Framework project that demonstrates the
fixes from the assessment: no secrets in source control, no direct
frontend-to-database access, business logic separated from request
handling, and a real test suite around the business-critical path
(placing an order).

## What's here and why

| Original problem | Where it's fixed | How |
|---|---|---|
| Secrets in the repo | `config/settings.py`, `.env.example`, `.gitignore` | All secrets (`DJANGO_SECRET_KEY`, DB creds, SMTP creds) are read from environment variables via `django-environ`. `SECRET_KEY` has **no fallback default** — the app refuses to start without one. The real `.env` is git-ignored; `.env.example` documents required variables with placeholder values only. |
| Frontend direct DB calls | `orders/views.py`, `orders/urls.py`, `REST_FRAMEWORK` in settings | The only way to reach the database is through authenticated DRF endpoints (`/api/orders/`, `/api/orders/place/`). `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]` is the project-wide default — new endpoints are locked down unless someone deliberately opens them up. |
| Business logic in route handlers | `orders/services.py` vs `orders/views.py` | All pricing, stock-check, and coupon logic lives in `orders/services.py` as plain functions that take Python values and return model instances — no dependency on `request`/`response`. Views (`orders/views.py`) only parse input, call one service function, and shape the HTTP response. |
| No tests | `orders/tests.py` | 8 tests exercise the service layer directly (validation errors, inventory conflicts, coupon math, and atomic rollback), with zero HTTP mocking required — this is only possible *because* the logic isn't tangled into the view. |

## Project layout

```
config/            # settings, root urls
products/          # Product model — single owner of product/stock data
coupons/           # Coupon model
orders/
  models.py        # Order, OrderItem
  services.py      # business logic: calculate_total(), place_order()
  exceptions.py     # OrderValidationError (→ 400), InventoryError (→ 409)
  serializers.py    # request-shape validation only, not business rules
  views.py          # thin DRF views — parse, call service, respond
  tests.py          # unit tests against the service layer
```

## Running it

```bash
pip install -r requirements.txt
cp .env.example .env        # then set a real DJANGO_SECRET_KEY
python manage.py migrate
python manage.py test       # 8 tests, all green
python manage.py createsuperuser
python manage.py runserver
```

## Trying the API

```bash
# 1. Get an auth token (create a user first via createsuperuser or admin)
curl -X POST http://127.0.0.1:8000/api/auth/token/ \
  -d "username=alice&password=yourpassword"

# 2. Place an order
curl -X POST http://127.0.0.1:8000/api/orders/place/ \
  -H "Authorization: Token <token>" \
  -H "Content-Type: application/json" \
  -d '{"items": [{"product_id": 1, "quantity": 3}], "coupon_code": "SAVE10"}'

# 3. List your orders
curl http://127.0.0.1:8000/api/orders/ -H "Authorization: Token <token>"
```

Unauthenticated requests to any `/api/orders/*` endpoint return `403`.
Malformed input (e.g. a non-integer `product_id`) is rejected by the
serializer with a `400` before it ever reaches the database — there is
no string-built SQL anywhere in this project for it to inject into.

## Notes on scope

This is a demonstration of the *pattern*, not a full production system —
things intentionally left out to keep the example legible:
- No frontend client is included (the point is that the API is what
  replaces direct DB access, from whatever client calls it).
- Django's ORM is the "repository layer" here — `products/models.py` /
  `orders/models.py` are the only code that constructs queries, which is
  Django's built-in equivalent to the hand-rolled repository classes in
  the original Node.js example.
- Only SQLite is configured by default; the `DATABASES` block in
  `config/settings.py` already reads host/user/password from the
  environment, so pointing it at Postgres/MySQL in production is a
  config change, not a code change.
