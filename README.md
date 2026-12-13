# Agentic Retail Click & Collect

FastAPI + SQLAlchemy/SQLite backend and Expo React Native frontend for inventory search, OTP-based stock reservations, curbside pickup, exchanges, supplier receiving and agent chat.

## Architecture

- SQLite is the source of truth for retail transactions and inventory.
- Redis is required for OTP and single-use verification tokens.
- MongoDB is optional and not required by the current transaction flows.
- Kafka is optional and disabled unless explicitly enabled.
- FastAPI exposes the backend at `http://127.0.0.1:8000`; Swagger is at `/docs`.

## Backend setup (Windows PowerShell)

From the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`. Set strong unique `APP_SECRET` and `STAFF_API_KEY` values. Make sure Redis is running and `REDIS_URL` points to it. For local development set `OTP_DELIVERY=console`; requested OTPs are printed in the backend terminal. SMS delivery is not implemented.

Preserve the existing `data\retail.db`. Do not delete it or run a schema reset. The current SQLAlchemy mappings were aligned with the columns in the supplied SQLite database. Seed only adds missing demo records and demo barcodes:

```powershell
python -m backend.seed
uvicorn backend.main:app --reload
```

Check:
- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/docs`

The health response reports which optional integrations connected. OTP routes will not work while Redis is disconnected.

## Frontend setup

Open a second PowerShell window:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run web
```

Open the Expo URL printed in the terminal. For a physical phone, edit `frontend/.env` and set `EXPO_PUBLIC_API_URL` to your computer's LAN IPv4 address, for example `http://192.168.1.20:8000`. The phone and computer must be on the same network. For Android emulator use `http://10.0.2.2:8000`.

Restart Expo after changing the frontend `.env`:

```powershell
npx expo start -c
```

## Main API workflows

- `GET /api/stores`, `/api/products`, `/api/variants`, `/api/inventory`
- `POST /api/otp/request`, `POST /api/otp/verify`
- `POST /api/reservations`, `POST /api/reservations/{hold_id}/cancel`
- `GET /api/orders/{order_code}`
- `POST /api/pickups/arrive`, `GET /api/pickups/active`
- `POST /api/pickups/{order_code}/scan`, `POST /api/pickups/{order_code}/complete`
- `POST /api/exchanges`, `/api/exchanges/scan`, `/api/exchanges/{id}/inspect`, `/api/exchanges/{id}/complete`
- `POST /api/suppliers`, `/api/purchase-orders`, `/api/shipments`
- `POST /api/shipments/{id}/verify`, `/api/shipments/{id}/receive`
- `POST /api/agent/chat`

A stock reservation code is also used as its pickup order code, avoiding a new link table in the supplied database. Completing a verified pickup consumes the reserved stock and marks the hold converted. Cancelling a hold releases reserved stock and cancels its pickup order.

## Tests

From the project root:

```powershell
pytest -q
```

The included smoke tests cover reservation/cancellation, reservation-to-pickup inventory consumption, and exchange QR/inspection/completion. The optional integration diagnostic can be run with `python check_integrations.py`.

## Important production gaps

This is a functional development baseline, not a production certification. Before deployment:
- Implement a real SMS provider; console OTP is development-only.
- Replace wildcard CORS with the exact frontend origins.
- Add proper staff authentication/authorization; a staff ID alone is not authentication.
- Configure HTTPS, secrets management, backups, monitoring and rate limits.
- Use a database with row-level locking (e.g. PostgreSQL) for concurrent production reservations; SQLite is suitable for local development and controlled demos.
- Add idempotency and audit policies for every customer/staff mutation.
