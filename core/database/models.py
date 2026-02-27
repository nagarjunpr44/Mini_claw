"""SQLAlchemy database models for trip planning and booking system."""

from datetime import datetime, date
from enum import Enum as PyEnum
from typing import Optional, Dict, List

from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    DateTime,
    Date,
    ForeignKey,
    Text,
    JSON,
    Enum,
)
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func

Base = declarative_base()


class TripStatus(str, PyEnum):
    """Trip planning and booking status."""
    PLANNING = "planning"
    RESEARCHING = "researching"
    BOOKING = "booking"
    BOOKED = "booked"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class BookingStatus(str, PyEnum):
    """Individual booking status."""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class Trip(Base):
    """Main trip entity storing high-level trip information."""
    
    __tablename__ = "trips"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_id = Column(String(50), unique=True, nullable=False, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    session_key = Column(String(100), nullable=True, index=True)
    
    # Trip details
    title = Column(String(200), nullable=True)
    destinations = Column(JSON, nullable=False)  # List of destination cities/countries
    origin = Column(String(100), nullable=True)  # Starting location
    budget = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    
    # Dates
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    
    # Status and metadata
    status = Column(Enum(TripStatus), default=TripStatus.PLANNING, nullable=False)
    total_cost = Column(Float, default=0.0)
    remaining_budget = Column(Float, nullable=True)
    
    # Preferences stored as JSON
    preferences = Column(JSON, nullable=True)  # Travel style, interests, dietary restrictions
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())
    booked_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    flights = relationship("FlightBooking", back_populates="trip", cascade="all, delete-orphan")
    hotels = relationship("HotelBooking", back_populates="trip", cascade="all, delete-orphan")
    itineraries = relationship("Itinerary", back_populates="trip", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Trip(id={self.trip_id}, destinations={self.destinations}, status={self.status.value})>"


class FlightBooking(Base):
    """Flight booking information."""
    
    __tablename__ = "flight_bookings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    booking_reference = Column(String(50), unique=True, nullable=False, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    
    # Flight details
    airline = Column(String(100), nullable=True)
    flight_number = Column(String(20), nullable=True)
    origin = Column(String(100), nullable=False)
    destination = Column(String(100), nullable=False)
    origin_airport = Column(String(10), nullable=True)  # IATA code
    destination_airport = Column(String(10), nullable=True)  # IATA code
    
    # Dates and times
    departure_date = Column(DateTime(timezone=True), nullable=False)
    arrival_date = Column(DateTime(timezone=True), nullable=True)
    return_date = Column(DateTime(timezone=True), nullable=True)
    
    # Passengers and pricing
    passengers = Column(Integer, default=1)
    cabin_class = Column(String(20), default="economy")  # economy, business, first
    price = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    
    # Additional details
    stops = Column(Integer, default=0)
    duration = Column(String(20), nullable=True)  # e.g., "5h 30m"
    booking_details = Column(JSON, nullable=True)  # Full API response
    
    # Status
    status = Column(Enum(BookingStatus), default=BookingStatus.PENDING, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationship
    trip = relationship("Trip", back_populates="flights")
    
    def __repr__(self):
        return f"<FlightBooking(ref={self.booking_reference}, {self.origin}->{self.destination}, status={self.status.value})>"


class HotelBooking(Base):
    """Hotel booking information."""
    
    __tablename__ = "hotel_bookings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    booking_reference = Column(String(50), unique=True, nullable=False, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    
    # Hotel details
    hotel_name = Column(String(200), nullable=False)
    hotel_chain = Column(String(100), nullable=True)
    location = Column(String(200), nullable=False)
    city = Column(String(100), nullable=False)
    country = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    
    # Stay details
    check_in_date = Column(Date, nullable=False)
    check_out_date = Column(Date, nullable=False)
    nights = Column(Integer, nullable=False)
    
    # Room details
    rooms = Column(Integer, default=1)
    room_type = Column(String(100), nullable=True)
    guests = Column(Integer, default=1)
    
    # Pricing
    price_per_night = Column(Float, nullable=True)
    total_price = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    
    # Additional details
    amenities = Column(JSON, nullable=True)  # List of amenities
    rating = Column(Float, nullable=True)  # Hotel rating (0-5)
    review_score = Column(Float, nullable=True)  # Review score
    booking_details = Column(JSON, nullable=True)  # Full API response
    
    # Status
    status = Column(Enum(BookingStatus), default=BookingStatus.PENDING, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationship
    trip = relationship("Trip", back_populates="hotels")
    
    def __repr__(self):
        return f"<HotelBooking(ref={self.booking_reference}, hotel={self.hotel_name}, status={self.status.value})>"


class Itinerary(Base):
    """Day-by-day trip itinerary."""
    
    __tablename__ = "itineraries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    
    # Day information
    day_number = Column(Integer, nullable=False)  # Day 1, Day 2, etc.
    date = Column(Date, nullable=False)
    title = Column(String(200), nullable=True)  # e.g., "Explore Tokyo"
    
    # Activities as structured JSON
    activities = Column(JSON, nullable=False)
    # Format: [{"time": "09:00", "activity": "Visit Senso-ji Temple", "location": "Asakusa", "notes": "..."}]
    
    # Daily summary
    description = Column(Text, nullable=True)
    highlights = Column(JSON, nullable=True)  # List of key highlights
    estimated_cost = Column(Float, nullable=True)
    
    # Weather for that day
    weather = Column(JSON, nullable=True)  # {"temp": 22, "condition": "sunny", "precipitation": 0}
    
    # Notes
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())
    
    # Relationship
    trip = relationship("Trip", back_populates="itineraries")
    
    def __repr__(self):
        return f"<Itinerary(trip_id={self.trip_id}, day={self.day_number}, date={self.date})>"
