import logging
import time

from fastapi import FastAPI,Request,Depends,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from db import get_db
from models import Trip,Route,Booking
from seed_data import DESK_NOW
from schemas import AISearchRequest, AISearchResponse, TripResponse, TripPageResponse
from algo import merge_sorted
from llm_client import extract_trip_query, LLMResponseError

logging.basicConfig(level=logging.INFO)

app = FastAPI (title="SeatDesk API")

## Allow exactly the frontend origin required by the assignment.
app.add_middleware(
    CORSMiddleware,
    allow_origins = ["http://localhost:5500"],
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