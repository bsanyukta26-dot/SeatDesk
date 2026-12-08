
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict


# -------------------------
# Authentication schemas
# -------------------------

class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8)
    full_name: str


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str


# -------------------------
# Trip schemas
# -------------------------

class TripResponse(BaseModel):
    id: int
    origin: str
    destination: str
    operator: str
    departure_at: str
    bus_type: str
    fare_inr: int
    seats_left: int


class TripPageResponse(BaseModel):
    items: List[TripResponse]
    total: int
    page: int
    limit: int


# -------------------------
# Booking schemas
# -------------------------

class BookingCreate(BaseModel):
    trip_id: int
    seats: int = Field(ge=1, le=6)


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    trip_id: int
    passenger_id: int
    seats: int
    amount_inr: int
    status: str
    created_at: str


class BookingPageResponse(BaseModel):
    items: List[BookingResponse]
    total: int
    page: int
    limit: int


class BookingStatusUpdate(BaseModel):
    status: str


class BookingCancelResponse(BaseModel):
    id: int
    status: str
    refund_inr: int


# -------------------------
# AI search schemas
# -------------------------

class TripQuery(BaseModel):
    origin: Optional[str] = None
    destination: Optional[str] = None
    max_fare_inr: Optional[int] = None
    bus_type: Optional[str] = None


class AISearchRequest(BaseModel):
    query: str


class AISearchResponse(BaseModel):
    parsed: TripQuery
    total: int
    trips: List[TripResponse]


# -------------------------
# Operator schemas
# -------------------------

class ReleaseStaleHoldsResponse(BaseModel):
    released: int
    booking_ids: List[int]

class OperatorSummaryResponse(BaseModel):
    revenue_inr: int
    bookings_by_status: Dict[str, int]
    busiest_route: Optional[str] = None
    busiest_route_seats: int
