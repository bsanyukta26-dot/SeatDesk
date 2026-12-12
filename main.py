import logging
import time
from datetime import datetime,timedelta

from fastapi import FastAPI,Request,Depends,HTTPException,BackgroundTasks,Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.orm import Session
from db import get_db
from models import Trip,Route,Booking,Ledger,User
from seed_data import DESK_NOW
from schemas import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    AISearchRequest,
    AISearchResponse,
    BookingCreate,
    BookingPageResponse,
    BookingResponse,
    BookingStatusUpdate,
    BookingCancelResponse,
    OperatorSummaryResponse,
    ReleaseStaleHoldsResponse,
    TripResponse,
    TripPageResponse,
)
from security import (
    require_roles,
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)
from algo import merge_sorted,cosine_similarity
from llm_client import extract_trip_query, LLMResponseError
from mock_llm import mock_embed
from advisories import ADVISORIES

logging.basicConfig(level=logging.INFO)

app = FastAPI (title="SeatDesk API")

## Allow exactly the frontend origin required by the assignment.
app.add_middleware(
    CORSMiddleware,
    allow_origins = [
    "http://localhost:5500",
    "https://seatdesk-web-cd9p.vercel.app",],
    allow_credentials = True,
    allow_methods = ["*"],
    allow_headers = ["*"],
)

# Measure and log every request.
@app.middleware("http")
async def process_time_middleware(request: Request, call_next):
    start_time = time.perf_counter()

    response = await call_next(request)

    elapsed_time = time.perf_counter() - start_time
    response.headers["X-Process-Time"] = str(elapsed_time)

    logging.info(
        "%s %s completed with status %s in %.6f seconds",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_time,
    )

    return response

@app.get("/health")
def health_check():
    return {"status" : "ok"}

@app.post(
    "/auth/register",
    response_model=TokenResponse,
    status_code=201,
)
def register_user(
    request: RegisterRequest,
    db: Session = Depends(get_db),
):
    # Check whether the email is already registered.
    existing_user = db.query(User).filter(
        User.email == request.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered",
        )

    # Bcrypt supports a maximum password length of 72 bytes.
    if len(request.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=422,
            detail="Password cannot exceed 72 bytes",
        )

    # Create a new passenger account.
    new_user = User(
        email=request.email,
        full_name=request.full_name,
        password_hash=hash_password(request.password),
        role="passenger",
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Return an access token after successful registration.
    access_token = create_access_token(new_user)

    return TokenResponse(access_token=access_token)

@app.post("/auth/login", response_model=TokenResponse)
def login_user(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    # Find the user by email.
    user = db.query(User).filter(
        User.email == request.email
    ).first()

    # Return the same error for an unknown email or incorrect password.
    if user is None or not verify_password(
        request.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Wrong email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Generate an access token after successful login.
    access_token = create_access_token(user)

    return TokenResponse(access_token=access_token)

@app.get("/auth/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
    )

@app.get("/trips", response_model = TripPageResponse)
def get_trips(
    origin : str = None,
    destination : str = None,
    max_fare : int = None,
    bus_type : str = None,
    page : int = 1,
    limit : int =10,
    db : Session = Depends(get_db),
):
    if max_fare is not None and max_fare <= 0:
        raise HTTPException(
            status_code=422,
            detail="max_fare must be a positive integer"
        )

    if page < 1:
        raise HTTPException(
            status_code=422,
            detail="page must at least be 1"
        )

    if limit < 1 or limit > 50:
        raise HTTPException(
            status_code=422,
            detail="limit must be between 1 and 50"
        )

    query = (
        db.query(Trip)
        .join(Route, Trip.route_id == Route.id)
        .filter(Trip.departure_at >= DESK_NOW)
    )

    if origin:
        query = query.filter(Route.origin.ilike(origin))

    if destination:
        query = query.filter(Route.destination.ilike(destination))

    if bus_type:
        query = query.filter(Trip.bus_type.ilike(bus_type))

    if max_fare is not None:
        query = query.filter(Trip.fare_inr <= max_fare)

    total = query.count()

    trips = (
        query.order_by(Trip.id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    items = []

    for trip in trips:
        route = trip.route

        booked_seats = (
            db.query(Booking)
            .filter(
                Booking.trip_id == trip.id,
                Booking.status.in_(
                    ["held", "confirmed", "boarded", "completed"]
                )
            )
            .with_entities(Booking.seats)
            .all()
        )

        seats_booked = sum(row[0] for row in booked_seats)
        seats_left = trip.total_seats - seats_booked

        items.append(
            TripResponse(
                id=trip.id,
                origin=route.origin,
                destination=route.destination,
                operator=trip.operator,
                departure_at=trip.departure_at,
                bus_type=trip.bus_type,
                fare_inr=trip.fare_inr,
                seats_left=seats_left,
            )
        )

    return TripPageResponse(
        items=items,
        total=total,
        page=page,
        limit=limit,
    )

@app.get("/trips/{trip_id}", response_model=TripResponse)
def get_trip(
    trip_id: int,
    db: Session = Depends(get_db),
):
    trip = db.query(Trip).filter(Trip.id == trip_id).first()

    if trip is None:
        raise HTTPException(
            status_code=404,
            detail="Trip not found"
        )

    route = trip.route

    booked_seats = (
        db.query(Booking)
        .filter(
            Booking.trip_id == trip.id,
            Booking.status.in_(
                ["held", "confirmed", "boarded", "completed"]
            )
        )
        .with_entities(Booking.seats)
        .all()
    )

    seats_booked = sum(row[0] for row in booked_seats)
    seats_left = trip.total_seats - seats_booked

    return TripResponse(
        id=trip.id,
        origin=route.origin,
        destination=route.destination,
        operator=trip.operator,
        departure_at=trip.departure_at,
        bus_type=trip.bus_type,
        fare_inr=trip.fare_inr,
        seats_left=seats_left,
    )

@app.get("/routes/{route_id}/timetable")
def get_route_timetable(
    route_id: int,
    operator_a: str,
    operator_b: str,
    db: Session = Depends(get_db),
):
    route = db.query(Route).filter(Route.id == route_id).first()

    if route is None:
        raise HTTPException(
            status_code=404,
            detail="Route not found"
        )

    trips_a = (
        db.query(Trip)
        .filter(
            Trip.route_id == route_id,
            Trip.operator == operator_a,
            Trip.departure_at >= DESK_NOW
        )
        .order_by(Trip.departure_at.asc())
        .all()
    )

    trips_b = (
        db.query(Trip)
        .filter(
            Trip.route_id == route_id,
            Trip.operator == operator_b,
            Trip.departure_at >= DESK_NOW
        )
        .order_by(Trip.departure_at.asc())
        .all()
    )

    merged_trips = merge_sorted(
        trips_a,
        trips_b,
        key=lambda trip: trip.departure_at
    )

    return [
        {
            "trip_id": trip.id,
            "operator": trip.operator,
            "departure_at": trip.departure_at,
        }
        for trip in merged_trips
    ]

@app.post("/ai/search", response_model=AISearchResponse)
def ai_trip_search(
    request: AISearchRequest,
    db: Session = Depends(get_db)
):
    # Parse the natural-language query
    try:
        parsed = extract_trip_query(request.query)
    except LLMResponseError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        )

    # Start with future trips
    query = (
        db.query(Trip, Route)
        .join(Route, Trip.route_id == Route.id)
        .filter(Trip.departure_at >= DESK_NOW)
    )

    # Apply extracted filters
    if parsed.origin:
        query = query.filter(Route.origin.ilike(parsed.origin))

    if parsed.destination:
        query = query.filter(Route.destination.ilike(parsed.destination))

    if parsed.max_fare_inr is not None:
        query = query.filter(Trip.fare_inr <= parsed.max_fare_inr)

    if parsed.bus_type:
        query = query.filter(Trip.bus_type.ilike(parsed.bus_type))

    # Count all matching trips before limiting results
    total = query.count()

    # Return the first five matching trips
    results = query.order_by(Trip.id.asc()).limit(5).all()

    trips = []

    for trip, route in results:
        booked_seats = (
            db.query(Booking)
            .filter(
                Booking.trip_id == trip.id,
                Booking.status.in_(
                    ["held", "confirmed", "boarded", "completed"]
                )
            )
            .with_entities(Booking.seats)
            .all()
        )

        seats_used = sum(row[0] for row in booked_seats)

        trips.append(
            TripResponse(
                id=trip.id,
                origin=route.origin,
                destination=route.destination,
                operator=trip.operator,
                departure_at=str(trip.departure_at),
                bus_type=trip.bus_type,
                fare_inr=trip.fare_inr,
                seats_left=trip.total_seats - seats_used
            )
        )

    return AISearchResponse(
        parsed=parsed,
        total=total,
        trips=trips
    )

def write_booking_notification(booking_id: int):
    with open("notifications.log", "a", encoding="utf-8") as notification_file:
        notification_file.write("booking {}:\n".format(booking_id))

@app.post("/bookings", response_model=BookingResponse, status_code=201)
def create_booking(
    request: BookingCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("passenger")),
):
    trip = db.query(Trip).filter(Trip.id == request.trip_id).first()

    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    if trip.departure_at < DESK_NOW:
        raise HTTPException(status_code=400, detail="Trip has already departed")

    booked_seats = (
        db.query(Booking)
        .filter(
            Booking.trip_id == trip.id,
            Booking.status.in_(["held", "confirmed", "boarded", "completed"]),
        )
        .with_entities(Booking.seats)
        .all()
    )

    seats_used = sum(row[0] for row in booked_seats)
    seats_left = trip.total_seats - seats_used

    if request.seats > seats_left:
        raise HTTPException(
            status_code=400,
            detail="{} seats are left".format(seats_left),
        )

    booking = Booking(
        trip_id=trip.id,
        passenger_id=current_user.id,
        seats=request.seats,
        amount_inr=request.seats * trip.fare_inr,
        status="held",
        created_at=DESK_NOW,
    )

    db.add(booking)
    db.commit()
    db.refresh(booking)

    background_tasks.add_task(write_booking_notification, booking.id)

    return booking

@app.get("/bookings", response_model=BookingPageResponse)
def get_bookings(
    page: int = 1,
    limit: int = 10,
    status: str = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("passenger", "operator")),
):
    if page < 1:
        raise HTTPException(status_code=422, detail="Page must be at least 1")

    if limit < 1 or limit > 50:
        raise HTTPException(status_code=422, detail="Limit must be between 1 and 50")

    query = db.query(Booking)

    if current_user.role == "passenger":
        query = query.filter(Booking.passenger_id == current_user.id)

    if status is not None:
        query = query.filter(Booking.status == status)

    total = query.count()

    bookings = (
        query.order_by(Booking.id)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return BookingPageResponse(
        items=bookings,
        total=total,
        page=page,
        limit=limit,
    )

@app.post("/bookings/{booking_id}/pay", response_model=BookingResponse)
def pay_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("passenger")),
):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()

    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    if booking.passenger_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your booking")

    if booking.status != "held":
        raise HTTPException(
            status_code=400,
            detail="Only held bookings can be paid",
        )

    booking.status = "confirmed"

    ledger_entry = Ledger(
        booking_id=booking.id,
        entry_type="charge",
        amount_inr=booking.amount_inr,
    )

    db.add(ledger_entry)
    db.commit()
    db.refresh(booking)

    return booking

@app.patch("/bookings/{booking_id}/status", response_model=BookingResponse)
def update_booking_status(
    booking_id: int,
    request: BookingStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("operator", "conductor")),
):
    if request.status not in ["boarded", "completed"]:
        raise HTTPException(
            status_code=422,
            detail="Status must be boarded or completed",
        )

    booking = db.query(Booking).filter(Booking.id == booking_id).first()

    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    if request.status == "boarded" and booking.status != "confirmed":
        raise HTTPException(
            status_code=400,
            detail="Only confirmed bookings can be boarded",
        )

    if request.status == "completed" and booking.status != "boarded":
        raise HTTPException(
            status_code=400,
            detail="Only boarded bookings can be completed",
        )

    booking.status = request.status

    db.commit()
    db.refresh(booking)

    return booking

@app.post(
    "/bookings/{booking_id}/cancel",
    response_model=BookingCancelResponse,
)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("passenger")),
):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()

    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    if booking.passenger_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your booking")

    if booking.status not in ["held", "confirmed"]:
        raise HTTPException(
            status_code=400,
            detail="Booking cannot be cancelled",
        )

    refund_inr = 0

    if booking.status == "confirmed":
        trip = db.query(Trip).filter(Trip.id == booking.trip_id).first()

        departure = datetime.strptime(
            trip.departure_at, "%Y-%m-%d %H:%M:%S"
        )
        desk_now = datetime.strptime(
            DESK_NOW, "%Y-%m-%d %H:%M:%S"
        )

        hours_until = (departure - desk_now).total_seconds() / 3600

        if hours_until >= 24:
            refund_percent = 90
        elif hours_until >= 12:
            refund_percent = 50
        else:
            refund_percent = 0

        refund_inr = booking.amount_inr * refund_percent // 100

        if refund_inr > 0:
            ledger_entry = Ledger(
                booking_id=booking.id,
                entry_type="refund",
                amount_inr=refund_inr,
            )
            db.add(ledger_entry)

    booking.status = "cancelled"

    db.commit()

    return BookingCancelResponse(
        id=booking.id,
        status=booking.status,
        refund_inr=refund_inr,
    )

@app.get("/operator/summary", response_model=OperatorSummaryResponse)
def operator_summary(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("operator")),
):
    # Calculate net revenue: charges minus refunds.
    charges = (
        db.query(func.coalesce(func.sum(Ledger.amount_inr), 0))
        .filter(Ledger.entry_type == "charge")
        .scalar()
    )

    refunds = (
        db.query(func.coalesce(func.sum(Ledger.amount_inr), 0))
        .filter(Ledger.entry_type == "refund")
        .scalar()
    )

    revenue_inr = charges - refunds

    # Count bookings by status.
    status_rows = (
        db.query(Booking.status, func.count(Booking.id))
        .group_by(Booking.status)
        .all()
    )

    bookings_by_status = {
        status: count for status, count in status_rows
    }

    # Find the route with the most seats in non-cancelled bookings.
    busiest = (
        db.query(
            Route.origin,
            Route.destination,
            Route.id,
            func.sum(Booking.seats).label("total_seats"),
        )
        .join(Trip, Trip.route_id == Route.id)
        .join(Booking, Booking.trip_id == Trip.id)
        .filter(Booking.status != "cancelled")
        .group_by(Route.id, Route.origin, Route.destination)
        .order_by(func.sum(Booking.seats).desc(), Route.id.asc())
        .first()
    )

    if busiest is None:
        busiest_route = None
        busiest_route_seats = 0
    else:
        busiest_route = "{} to {}".format(
            busiest.origin, busiest.destination
        )
        busiest_route_seats = busiest.total_seats

    return OperatorSummaryResponse(
        revenue_inr=revenue_inr,
        bookings_by_status=bookings_by_status,
        busiest_route=busiest_route,
        busiest_route_seats=busiest_route_seats,
    )

@app.post(
    "/operator/release-stale-holds",
    response_model=ReleaseStaleHoldsResponse,
)
def release_stale_holds(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("operator")),
):
    desk_now = datetime.strptime(DESK_NOW, "%Y-%m-%d %H:%M:%S")
    stale_before = desk_now - timedelta(minutes=15)

    held_bookings = (
        db.query(Booking)
        .filter(Booking.status == "held")
        .order_by(Booking.id.asc())
        .all()
    )

    released_ids = []

    for booking in held_bookings:
        created_at = datetime.strptime(
            booking.created_at, "%Y-%m-%d %H:%M:%S"
        )

        if created_at < stale_before:
            booking.status = "cancelled"
            released_ids.append(booking.id)

    db.commit()

    return ReleaseStaleHoldsResponse(
        released=len(released_ids),
        booking_ids=released_ids,
    )

@app.get("/advisories/search")
def search_advisories(
    q: str = Query(..., min_length=3),
    top_k: int = Query(3, ge=1, le=8),
):
    query_vector = mock_embed(q)

    results = []

    for advisory in ADVISORIES:
        advisory_text = advisory["title"] + " " + advisory["text"]
        advisory_vector = mock_embed(advisory_text)

        score = cosine_similarity(query_vector, advisory_vector)

        results.append({
            "id": advisory["id"],
            "title": advisory["title"],
            "score": round(score, 4),
        })

    results.sort(key=lambda item: (-item["score"], item["id"]))

    return results[:top_k]
