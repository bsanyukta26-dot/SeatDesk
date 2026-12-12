# SeatDesk — Secured Seat-Booking Desk

A secured REST API and browser client for intercity bus seat booking. The project includes a SQLAlchemy database, deterministic seed data, SQL reports, JWT authentication, role-based booking operations, an algorithms toolkit, an offline assistant layer and a browser interface.

All project data is synthetic. All monetary values are in INR.

---

# 1. Run

## Setup from a clean clone

Run these commands from the repository root terminal.

```bash
python -m venv .venv
```

Activate the virtual environment in Git Bash on Windows:

```bash
source .venv/Scripts/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create the local environment file:

```bash
cp .env.example .env

Load the database and seed data
python load_seed.py
```
Start the API:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

Open a second terminal, activate the virtual environment if necessary, and serve the frontend:

```bash
cd web
python -m http.server 5500
```

Open the browser client at:

```text
http://localhost:5500
```

The API runs at:

```text
http://127.0.0.1:8000
```
Swagger API documentation:

```text
http://127.0.0.1:8000/docs
```

---

## SeatDesk – Deployment Links

- **Frontend (Vercel):** https://seatdesk-web-cd9p.vercel.app
- **Backend API (Render):** https://seatdesk-4lxp.onrender.com
- **GitHub Repository:** https://github.com/bsanyukta26-dot/SeatDesk

### Deployment Stack
- Frontend: Vercel
- Backend: Render (FastAPI)
- Database: Neon PostgreSQL

# 2. Configuration

The application reads its configuration from `.env`. The `.env` file is not committed to the repository.

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy database connection | `sqlite:///./seatdesk.db` |
| `JWT_SECRET` | Secret used to sign JWT tokens | Development-only secret in `.env.example` |
| `JWT_EXPIRE_MINUTES` | JWT token expiry duration | `60` |
| `LLM_MODE` | Assistant model mode | `mock` |
| `GEMINI_API_KEY` | Optional hosted Gemini API key | Blank |

## Database

The default database is SQLite:

```text
sqlite:///./seatdesk.db
```

No external database account or server is required.

A hosted PostgreSQL database is optional. If PostgreSQL is used, set its connection URL through `DATABASE_URL`. When inserting seed records with explicit IDs, PostgreSQL sequences must be advanced for all five tables after loading the data.

## Assistant mode

The default is:

```text
LLM_MODE=mock
```

The mock mode uses the supplied `mock_llm.py` and works offline without an API key.

An optional hosted Gemini mode can be configured using `LLM_MODE=gemini` and `GEMINI_API_KEY`. The key must remain in `.env` and must never be committed.

## Fixed desk clock

All booking and cancellation time calculations use:

```text
DESK_NOW = 2026-12-01 09:00:00
```

The application uses this fixed time from `seed_data.py`, not the computer's current time.

---

# 3. Endpoint table

The following table documents the application's API endpoints, their intended access and their expected success and failure status codes.

| Method | Endpoint | Access | Success | Failure |
|---|---|---|---|---|
| GET | `/health` | Public | 200 | — |
| POST | `/auth/register` | Public | 201 | 400, 422 |
| POST | `/auth/login` | Public | 200 | 401, 422 |
| GET | `/auth/me` | Authenticated user | 200 | 401 |
| GET | `/trips` | Public | 200 | 422 |
| GET | `/trips/{trip_id}` | Public | 200 | 404 |
| POST | `/bookings` | Passenger | 201 | 400, 401, 403, 404, 422 |
| GET | `/bookings` | Passenger or operator | 200 | 401, 403, 422 |
| POST | `/bookings/{booking_id}/pay` | Booking owner | 200 | 400, 401, 403, 404 |
| PATCH | `/bookings/{booking_id}/status` | Operator or conductor | 200 | 400, 401, 403, 404, 422 |
| POST | `/bookings/{booking_id}/cancel` | Booking owner | 200 | 400, 401, 403, 404 |
| GET | `/operator/summary` | Operator | 200 | 401, 403 |
| POST | `/operator/release-stale-holds` | Operator | 200 | 401, 403 |
| GET | `/routes/{route_id}/timetable` | Public | 200 | 404, 422 |
| POST | `/ai/search` | Public | 200 | 422, 502 |
| GET | `/advisories/search` | Public | 200 | 422 |

All error responses use FastAPI's JSON `detail` format. Database-row endpoints use response models to prevent sensitive fields such as `password_hash` from being exposed.

---

# 4. Algorithms

The following table describes the five functions implemented in `algo.py`.

| Function | Approach | Time complexity | Measured count |
|---|---|---|---|
| `merge_sorted` | Two-pointer merge | O(n + m) | — |
| `second_highest_fare` | One-pass tracking of two distinct maximum values | O(n) | — |
| `duplicate_bookings` | Dictionary-based frequency counting | O(n + k log k) including sorted output | — |
| `pairs_for_budget_nested` | Two nested loops | O(n²) | 1225 comparisons |
| `pairs_for_budget_hashed` | Dictionary of previously seen fare indices | O(n + r log r) including result sorting | 50 lookups |

Here, `n` and `m` represent input-list lengths, `k` is the number of duplicate pairs, and `r` is the number of matching index pairs.

The nested implementation checks every possible pair of 50 fares, producing 1225 comparisons. The hashed implementation performs one dictionary lookup per fare, producing 50 lookups. Dictionary lookup is expected O(1) on average, so the number of lookups grows linearly with the number of fares rather than quadratically.

---

# 5. Verification log

All results below are recorded from actual tests. Pending entries must be updated with the observed status codes, response bodies and outputs before final submission.

## Part A — Database and SQL reports

### Seed loader repeatability

**Test:** Run `python load_seed.py` twice.

**Observed output — first run:**

```text
loaded: users=20 routes=10 trips=50 bookings=110 ledger=102
```

**Observed output — second run:**

```text
loaded: users=20 routes=10 trips=50 bookings=110 ledger=102
```

**Result:** PASS

### R1 — Booking summary by route

Observed columns:

```text
origin, destination, bookings, seats, amount_inr
```

Observed rows:

```text
Bengaluru | Chennai       | 6  | 24 | 16440
Bengaluru | Hyderabad     | 11 | 27 | 33070
Chennai   | Bengaluru     | 9  | 21 | 12230
Goa       | Mumbai        | 16 | 38 | 37440
Hyderabad | Bengaluru     | 7  | 21 | 27900
Hyderabad | Pune           | 10 | 18 | 14220
Mumbai    | Goa            | 7  | 17 | 15450
Mumbai    | Pune           | 10 | 29 | 9730
Pune      | Goa            | 8  | 24 | 22100
Pune      | Mumbai         | 8  | 21 | 6620
```

**Result:** PASS — 10 rows observed.

### R2 — Revenue by bus type

Observed rows:

```text
AC Seater   | 67750
AC Sleeper  | 70000
```

Non-AC Seater was excluded because its total was 57450.

**Result:** PASS — 2 rows observed.

### R3 — Trips without bookings

Observed rows:

```text
13 | Bengaluru | Hyderabad | 0
17 | Hyderabad | Bengaluru | 0
20 | Hyderabad | Bengaluru | 0
50 | Hyderabad | Pune      | 0
```

**Result:** PASS — 4 rows observed.

**Interpretation:** An INNER JOIN between trips and bookings returns 46 trips because four trips have no bookings. For each of those four trips, `COUNT(*)` with a LEFT JOIN would return 1 because the join still produces one row containing NULL booking values. `COUNT(b.id)` correctly returns 0 because it counts only non-NULL booking IDs.

### R4 — Stale held bookings

Observed booking IDs:

```text
8, 11, 14, 25, 28, 58, 63, 78, 104, 105, 106, 107
```

Observed created_at values:

```text
8   | 2026-12-01 08:40:00
11  | 2026-12-01 08:02:00
14  | 2026-12-01 08:34:00
25  | 2026-12-01 08:02:00
28  | 2026-12-01 08:07:00
58  | 2026-12-01 08:41:00
63  | 2026-12-01 08:44:00
78  | 2026-12-01 08:29:00
104 | 2026-12-01 08:36:00
105 | 2026-12-01 08:09:00
106 | 2026-12-01 08:20:00
107 | 2026-12-01 08:21:00
```

**Result:** PASS — 12 rows observed.

### R5 — Ledger totals

Observed rows:

```text
charge | 90 | 195670
refund | 12 | 12965
```

Net amount:

```text
182705
```

**Result:** PASS — 2 rows observed.

---

## Part B — Secured API verification

The walkthrough must be executed in order on a freshly loaded database. Do not reload the database between W01 and W28.

### W01 — Health endpoint

Request: `GET /health`

```json
{"status":"ok"}
```
Observed:
```text
HTTP/1.1 200 OK

Response:
```json
{"status":"ok"}
```
Result: PASS

### W02 — Invalid login

Request: Login as `aarav@mail.test` using an incorrect password.

Observed:

```text
HTTP/1.1 401 Unauthorized
www-authenticate: Bearer
```
Response:
```json
{"detail":"Wrong email or password"}
```
Result: PASS

### W03 — Authenticated user details

Request: `GET /auth/me` using Aarav's valid token.

Observed:
```text
HTTP/1.1 200 OK
```
Response:
```json
{"id":5,"email":"aarav@mail.test","full_name":"Aarav Rao","role":"passenger"}
```
`password_hash` was not returned.

Result: PASS

### W04 — Missing authentication

Request: `GET /auth/me` without a token.

Observed:
```text
HTTP/1.1 401 Unauthorized
www-authenticate: Bearer
```
Response:
```json
{"detail":"Not authenticated"}
```
Result: PASS

### W05 — New user registration

Request:
```json
{
  "email": "new.user@mail.test",
  "password": "Passw0rd!",
  "full_name": "New User"
}
```
Observed HTTP status:
```text
HTTP/1.1 201 Created
```
Response contained `access_token` and `token_type`. Token omitted from this log for security.

Result: PASS

### W06 — Duplicate registration

Observed:
```text
HTTP/1.1 400 Bad Request
```
Response:
```json
{"detail":"Email already registered"}
```
Result: PASS

### W07 — Password shorter than eight characters

Request used password `short`.

Observed:
```text
HTTP/1.1 422 Unprocessable Entity
```
Response:
```json
{"detail":[{"type":"string_too_short","loc":["body","password"],"msg":"String should have at least 8 characters","input":"short","ctx":{"min_length":8}}]}
```
Result: PASS

### W08 — Default trips listing
Request: `GET /trips` 

Observed output: 
```text
HTTP/1.1 200 OK
x-process-time: 0.11220394600000105

Response:
{
  "total": 40,
  "page": 1,
  "limit": 10,
  "trip_ids": [2, 3, 4, 5, 7, 8, 9, 10, 12, 13]
}

{
  "id": 2,
  "origin": "Bengaluru",
  "destination": "Chennai",
  "operator": "Highway Kings",
  "departure_at": "2026-12-01 18:00:00",
  "bus_type": "AC Sleeper",
  "fare_inr": 920,
  "seats_left": 26
}

Result: PASS

### W09 — Origin and destination filters

Request: `/trips?origin=Pune&destination=Goa`

Observed output: 
```text
HTTP/1.1 200 OK
x-process-time: 0.04020496000003959

Response:
{
  "total": 4,
  "page": 1,
  "limit": 10,
  "trip_ids": [42, 43, 44, 45]
}

Result: PASS

### W10 — Maximum fare filter

Request: `/trips?max_fare=600`

Observed output: 
```text
HTTP/1.1 200 OK
x-process-time: 0.034655037999982596

Result: PASS

Response:
{
  "total": 12,
  "page": 1,
  "limit": 10,
  "trip_ids": [5, 8, 9, 10, 22, 23, 24, 25, 27, 28]
}

### W11 — Combined filters

Request: `/trips?origin=pune&destination=goa&max_fare=800`

Observed output: 
```text
HTTP/1.1 200 OK
x-process-time: 0.028132104000064828

Response:
{
  "total": 2,
  "page": 1,
  "limit": 10,
  "trip_ids": [42, 43]
}

Result: PASS

### W12 — Pagination

Request: `/trips?page=2&limit=15`

Observed output: 
```text
HTTP/1.1 200 OK
x-process-time: 0.06635551299996223

Response:
{
  "total": 40,
  "page": 2,
  "limit": 15,
  "trip_ids": [20, 22, 23, 24, 25, 27, 28, 29, 30, 32, 33, 34, 35, 37, 38]
}

Result: PASS

### W13 — Invalid trip query parameters

Requests:
- `/trips?max_fare=0`
- `/trips?limit=51`

Observed output: 

Test 1:
Request: `GET /trips?max_fare=0`

Observed:
HTTP/1.1 422 Unprocessable Entity

Response:
{"detail":"max_fare must be a positive integer"}

Result: PASS

Test 2:
Request: GET /trips?limit=51

Observed:
HTTP/1.1 422 Unprocessable Entity

Response:
{"detail":"limit must be between 1 and 50"}

Result: PASS

### W14 — Individual trip lookup

Requests:
- `GET /trips/22`
- `GET /trips/999`

Observed output: 

Test 1 — Existing trip:

Request: `GET /trips/22`

Observed:
```text
HTTP/1.1 200 OK

Response:
{
  "id": 22,
  "origin": "Pune",
  "destination": "Mumbai",
  "operator": "Highway Kings",
  "departure_at": "2026-12-01 18:00:00",
  "bus_type": "AC Seater",
  "fare_inr": 280,
  "seats_left": 35
}

Result: PASS

Test 2 — Nonexistent trip:

Request: `GET /trips/999`

Observed:
```text
HTTP/1.1 404 Not Found

Response:
{"detail":"Trip not found"}

Result: PASS


### W15 — Passenger denied operator summary

Request: Aarav accesses `GET /operator/summary`.

Observed output: 

GET /operator/summary
Authenticated as: aarav@mail.test (passenger)

Observed:
HTTP/1.1 403 Forbidden
X-Process-Time: 0.06487645499964856

Response:
{"detail":"Insufficient permissions"}

Result: PASS


### W16 — Operator summary

Request: `GET /operator/summary` as `ops.manager@seatdesk.test`.

Observed output: 

Request:
GET /operator/summary
Authenticated as: ops.manager@seatdesk.test

Observed:
HTTP/1.1 200 OK
X-Process-Time: 0.4568454099999144

Response:
{
  "revenue_inr": 182705,
  "bookings_by_status": {
    "cancelled": 18,
    "completed": 16,
    "confirmed": 62,
    "held": 14
  },
  "busiest_route": "Goa to Mumbai",
  "busiest_route_seats": 38
}

Result: PASS


### W17 — Release stale holds

First request:
POST /operator/release-stale-holds
HTTP/1.1 200 OK
X-Process-Time: 0.538300973999867

{"released":12,"booking_ids":[8,11,14,25,28,58,63,78,104,105,106,107]}

Second request:
POST /operator/release-stale-holds
HTTP/1.1 200 OK
X-Process-Time: 0.011907068999789772

{"released":0,"booking_ids":[]}

Result: PASS


### W18 — Operator summary after stale-hold release

Request:
GET /operator/summary
Authenticated as: ops.manager@seatdesk.test

Observed response:
HTTP/1.1 200 OK
X-Process-Time: 0.01662134500020329

{
  "revenue_inr": 182705,
  "bookings_by_status": {
    "cancelled": 30,
    "completed": 16,
    "confirmed": 62,
    "held": 2
  },
  "busiest_route": "Goa to Mumbai",
  "busiest_route_seats": 34
}

Result: PASS


### W19 - Passenger creates a booking

POST /bookings (Aarav, trip_id=22, seats=3)

HTTP/1.1 201 Created

{"id":111,"trip_id":22,"passenger_id":5,"seats":3,"amount_inr":840,"status":"held","created_at":"2026-12-01 09:00:00"}

notifications.log:
booking 111:

GET /trips/22

HTTP/1.1 200 OK

{"id":22,"origin":"Pune","destination":"Mumbai","operator":"Highway Kings","departure_at":"2026-12-01 18:00:00","bus_type":"AC Seater","fare_inr":280,"seats_left":32}


### W20 — Booking validation and authorisation checks

POST /bookings, seats=0
HTTP/1.1 422 Unprocessable Entity

POST /bookings, seats=7
HTTP/1.1 422 Unprocessable Entity

POST /bookings, trip_id=999, seats=1
HTTP/1.1 404 Not Found
{"detail":"Trip not found"}

POST /bookings, trip_id=1, seats=1
HTTP/1.1 400 Bad Request
{"detail":"Trip has already departed"}

POST /bookings as operator
HTTP/1.1 403 Forbidden
{"detail":"Insufficient permissions"}

POST /bookings without token
HTTP/1.1 401 Unauthorized
{"detail":"Not authenticated"}

Result: PASS

### W21 — Seat availability and overbooking prevention

POST /bookings, trip_id=15, seats=6 (four requests)
HTTP/1.1 201 Created
Booking IDs: 112, 113, 114, 115
Each booking: 6 seats, amount_inr=8940, status=held

GET /trips/15
HTTP/1.1 200 OK
seats_left=0

POST /bookings, trip_id=15, seats=1
HTTP/1.1 400 Bad Request
{"detail":"0 seats are left"}

Result: PASS


### W22 — Booking payment and passenger authorization

POST /bookings/111/pay as Diya
HTTP/1.1 403 Forbidden
{"detail":"Not your booking"}

POST /bookings/111/pay as Aarav
HTTP/1.1 200 OK
{"id":111,"trip_id":22,"passenger_id":5,"seats":3,"amount_inr":840,"status":"confirmed","created_at":"2026-12-01 09:00:00"}

POST /bookings/111/pay again as Aarav
HTTP/1.1 400 Bad Request
{"detail":"Only held bookings can be paid"}

Result: PASS


### W23 — Operator summary after payment

GET /operator/summary

HTTP/1.1 200 OK

{"revenue_inr":183545,"bookings_by_status":{"cancelled":30,"completed":16,"confirmed":63,"held":6},"busiest_route":"Bengaluru to Hyderabad","busiest_route_seats":47}

Result: PASS


### W24 — Booking status lifecycle and role authorization

1. Aarav (passenger) PATCH /bookings/111/status {"status":"boarded"}
HTTP/1.1 403 Forbidden
{"detail":"Insufficient permissions"}

2. Conductor PATCH /bookings/111/status {"status":"completed"} before boarding
HTTP/1.1 400 Bad Request
{"detail":"Only boarded bookings can be completed"}

3. Conductor PATCH /bookings/111/status {"status":"held"}
HTTP/1.1 422 Unprocessable Entity
{"detail":"Status must be boarded or completed"}

4. Conductor PATCH /bookings/111/status {"status":"boarded"}
HTTP/1.1 200 OK
{"id":111,"trip_id":22,"passenger_id":5,"seats":3,"amount_inr":840,"status":"boarded","created_at":"2026-12-01 09:00:00"}

5. Conductor attempts boarded again
HTTP/1.1 400 Bad Request
{"detail":"Only confirmed bookings can be boarded"}

6. Conductor PATCH /bookings/111/status {"status":"completed"}
HTTP/1.1 200 OK
{"id":111,"trip_id":22,"passenger_id":5,"seats":3,"amount_inr":840,"status":"completed","created_at":"2026-12-01 09:00:00"}

7. Aarav POST /bookings/111/cancel
HTTP/1.1 400 Bad Request
{"detail":"Booking cannot be cancelled"}

Result: PASS


### W25 — Booking cancellations and refunds

1. Dev POST /bookings/3/cancel
HTTP/1.1 200 OK
{"id":3,"status":"cancelled","refund_inr":740}

2. Ishaan POST /bookings/18/cancel
HTTP/1.1 200 OK
{"id":18,"status":"cancelled","refund_inr":2034}

3. Rohan POST /bookings/1/cancel
HTTP/1.1 200 OK
{"id":1,"status":"cancelled","refund_inr":0}

4. Rohan repeats POST /bookings/1/cancel
HTTP/1.1 400 Bad Request
{"detail":"Booking cannot be cancelled"}

5. Kabir POST /bookings/6/cancel (held booking)
HTTP/1.1 200 OK
{"id":6,"status":"cancelled","refund_inr":0}

6. Rohan POST /bookings/2/cancel (another passenger's booking)
HTTP/1.1 403 Forbidden
{"detail":"Not your booking"}

Result: PASS


### W26 — Operator booking list filtered by status

GET /bookings?status=held (operator)

HTTP/1.1 200 OK

total=5, page=1, limit=10
Booking IDs: [38, 112, 113, 114, 115]

Result: PASS


### W27 — Booking list permissions

1. GET /bookings (Aarav)
HTTP/1.1 200 OK
total=15, page=1, limit=10
Booking IDs: [22, 27, 28, 35, 41, 62, 72, 82, 91, 106]

2. GET /bookings (conductor.one)
HTTP/1.1 403 Forbidden
{"detail":"Insufficient permissions"}

3. GET /bookings (ops.manager)
HTTP/1.1 200 OK
total=115, page=1, limit=10
First-page booking IDs: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

Result: PASS


### W28 — Final operator summary

GET /operator/summary

HTTP/1.1 200 OK

{"revenue_inr":180771,"bookings_by_status":{"cancelled":34,"completed":17,"confirmed":59,"held":5},"busiest_route":"Bengaluru to Hyderabad","busiest_route_seats":45}

Result: PASS


### Additional Part B security verification

Altered JWT test: PASS

Endpoint: GET /auth/me
Token: Valid Aarav token with altered signature
HTTP 401 Unauthorized
Response: {"detail":"Invalid or expired token"}

Response-model verification: PASS

Endpoint: GET /auth/me
HTTP 200 OK
Returned fields: id, email, full_name, role
password_hash: Not exposed

Middleware verification: PASS

GET /health
HTTP 200 OK
X-Process-Time: Present
Request log:
INFO:root:GET /health completed with status 200 in 0.005735 seconds

CORS verification: PASS

1. Allowed origin: http://localhost:5500
Preflight: OPTIONS /bookings
HTTP 200 OK
Access-Control-Allow-Origin: http://localhost:5500

2. Disallowed origin: http://evil.test
Preflight: OPTIONS /bookings
HTTP 400 Bad Request
Response: Disallowed CORS origin
Access-Control-Allow-Origin: Not present


## Part C — Algorithms and assistant verification

### C1 — Algorithms toolkit: PASS

merge_sorted:
All 3 reference cases passed, including equal-key stability.

second_highest_fare:
[920, 700, 920, 690, 700] → 700
[500, 500] → None
[] → None

duplicate_bookings:
Reference case → [(1, 2)]
Seeded data → [(6, 15), (15, 48), (18, 47), (20, 43)]

Seeded fares:
Count = 50
Second highest = 1500

Budget pair tests:
Budget 1000: both methods returned 4 matching pairs.
Budget 1500: both methods returned 11 matching pairs.
Nested comparisons = 1225
Hashed dictionary lookups = 50


### C2 — Combined timetable: PASS

GET /routes/1/timetable:
- Coastline Express + Highway Kings → HTTP 200, trip IDs [2, 3, 4, 5].
- Swapped operator parameters → HTTP 200, same trip IDs and order.
- Highway Kings + Nobody → HTTP 200, trip IDs [2, 4].
- Unknown route 999 with required operator parameters → HTTP 404, "Route not found".


### C3 — Free-text AI trip search: PASS

POST /ai/search:
- "Pune to Goa under 800" → total 2, IDs [42, 43].
- "I need an AC sleeper from Mumbai to Goa below INR 1,200" → total 0, IDs [].
- "non ac bus Hyderabad to Pune" → total 2, IDs [47, 48].
- "anything leaving Chennai" → total 4, IDs [7, 8, 9, 10].
- "cheap bus to Bengaluru within 600 rupees" → total 3, IDs [8, 9, 10].
- "hello there" → HTTP 502, empty LLM response.
- "Delhi to Jaipur under 500" → HTTP 502, empty LLM response.


### C4 — Advisory search: PASS

**Cosine similarity checks:**
- All five reference checks passed within the required tolerance.
- Actual results: `1.0`, `0.0`, `0.0`, `1.0`, `0.4999999999999999`.
- Comparisons used floating-point tolerance (`math.isclose`).

**GET /advisories/search:**
- `refund for cancelling a ticket` → IDs 1, 3, 8; scores 0.4042, 0.3397, 0.2981.
- `luggage kg allowance` → IDs 2, 6, 3; scores 0.6236, 0.2722, 0.2265.
- `pay seat hold within minutes` → IDs 5, 7, 3; scores 0.6025, 0.2683, 0.2631.
- `child ticket` → IDs 7, 3, 8; scores 0.4243, 0.2774, 0.1826.
- Query `ab` → HTTP 422 (minimum query length validation).
---


## Part D — Frontend verification

**F1 — Initial page load: PASS**

- Action: Opened the SeatDesk frontend after loading a fresh database.
- Observed: 10 trip cards displayed.
- Message: `40 trips found`.

**F2 — Search by origin and destination: PASS**

- Action: Entered Pune as origin and Goa as destination, leaving max fare empty.
- Observed: Exactly 4 trip cards displayed.
- Message: `4 trips found`.
- Card details: Different buses, departure details, fares, and seat availability displayed.
- Network verification: GET request URL matched `/trips?origin=Pune&destination=Goa`.

**F3 — Max-fare validation: PASS**

- Action: Entered `abc` and `0` separately in the Max Fare field and submitted each search.
- Observed: Both inputs displayed the exact message `Max fare must be a positive whole number`.
- Network verification: No `/trips` request was sent for either invalid input.

**F4 — Search using max fare only: PASS**

- Action: Cleared Departure and Destination and entered `600` in Max Fare.
- Observed: Message displayed `12 trips found`.
- Display: Exactly 10 trip cards appeared.

**F5 — No trips found: PASS**

- Action: Entered `Delhi` as Departure, leaving Destination and Max Fare empty.
- Observed: No trip cards were displayed.
- Empty-state verification: Exactly one `.empty` element displayed `No trips found`.

**F6 — Booking while signed out: PASS**

- Action: Searched Pune to Goa and clicked Book Seat on the first trip card while signed out.
- Observed: Message displayed `Please log in first`.
- Network verification: No `/bookings` request was sent.

**F7 — Login with incorrect password: PASS**

- Action: Attempted login using `diya@mail.test` with an incorrect password.
- Observed: Message displayed `Wrong email or password`.
- Local Storage verification: `localStorage.getItem("seatdesk_token")` returned `null`.

**F8 — Login with correct password: PASS**

- Action: Logged in using `diya@mail.test` and password `SeatDesk@2026`.
- Observed: Message displayed `Logged in as diya@mail.test`.
- Local Storage verification: `seatdesk_token` contained a JWT with three parts separated by two dots.

**F9 — Successful seat booking and confirmation: PASS**

- Action: Logged in as `diya@mail.test`, searched for Pune to Goa, and clicked Book Seat on trip ID `42`.
- Request verification: `POST /bookings` returned HTTP `201 Created`.
- Request data: `trip_id=42`, `seats=1`.
- Observed confirmation: `Seat held: booking #130, INR 620`.
- Frontend verification: The booking confirmation appeared correctly and remained visible after the trip results refreshed.
- Browser serving: Used Python's built-in HTTP server (`python -m http.server 5500`) instead of VS Code Live Server to prevent unwanted page reloads during booking.

**F10 — Seat availability update after booking: PASS**

- Action: Booked one seat on the Pune to Goa trip (Trip ID: `42`).
- Initial seat availability (freshly seeded database): `41 seats left`.
- After successful booking: `40 seats left`.
- Verification: The available seat count decreases by one after a successful booking.
- Frontend verification: Updated seat availability is displayed on the corresponding trip card after the results refresh.

### Frontend implementation checks

The following implementation requirements were verified:

- **HTML IDs:** All required HTML IDs are present, including `login-form`, `email`, `password`, `search-form`, `origin`, `destination`, `max-fare`, `message`, and `trip-list`.
- **CSS layout:** Navigation uses Flexbox, and trip cards use a responsive CSS Grid layout.
- **Search validation:** Invalid maximum fares are rejected before sending an API request. The exact required validation message is displayed.
- **Promise chain:** API requests use the required JavaScript Promise-based `.then()` and `.catch()` handling.
- **Network errors:** Network failures display the exact message `Could not reach SeatDesk`.
- **Trip card rendering:** Trip cards are created using `document.createElement()`, `appendChild()`, and `textContent`.
- **Safe rendering:** API response data is not inserted using `innerHTML`.
- **Event delegation:** Exactly one delegated click listener is attached to `#trip-list` for booking buttons.
- **Login authentication:** JWT authentication tokens are stored in Local Storage under `seatdesk_token`.
- **Booking confirmation:** Successful booking refreshes the trip cards while preserving the booking confirmation message.

**Observed evidence: VERIFIED**

All listed frontend implementation checks were reviewed against the project requirements and tested during frontend verification.
---

## Final submission checks

### README

- [x] Required five sections appear in the specified order.
- [x] All W01–W28 results are pasted.
- [x] R1–R5 outputs and R3 interpretation are included.
- [x] CORS evidence is included.
- [x] C1–C4 results are included.
- [x] F1–F10 results are included.
- [x] Endpoint table includes every API endpoint and its role/status codes.
- [x] Algorithm complexity table includes the measured counts.
- [x] No extra external links are included.

### Repository hygiene

- [x] At least 10 meaningful commits.
- [x] Each commit message contains at least three words.
- [x] No `.env` or real secret is committed.
- [x] `.gitignore` excludes `.env`, database files, logs, Python cache and virtual environments.
- [x] `.env.example` is present and runnable.
- [x] `requirements.txt` contains pinned versions actually used.
- [x] All final work is merged into the `main` branch.

**Final verification status:** COMPLETED

**Submission repository:** https://github.com/bsanyukta26-dot/SeatDesk