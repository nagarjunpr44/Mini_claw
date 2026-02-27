"""Repository layer for trip and booking database operations."""

import logging
import uuid
from datetime import datetime, date
from typing import List, Optional, Dict, Any

from sqlalchemy import select, and_, or_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.database.models import (
    Trip,
    FlightBooking,
    HotelBooking,
    Itinerary,
    TripStatus,
    BookingStatus,
)
from core.database.connection import get_db_session

logger = logging.getLogger(__name__)


class TripRepository:
    """Repository for trip and booking operations."""
    
    @staticmethod
    def _generate_trip_id() -> str:
        """Generate unique trip ID."""
        return f"TRIP-{uuid.uuid4().hex[:12].upper()}"
    
    @staticmethod
    def _generate_booking_reference(prefix: str = "BK") -> str:
        """Generate unique booking reference."""
        return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"
    
    async def create_trip(
        self,
        user_id: str,
        destinations: List[str],
        budget: float,
        start_date: date,
        end_date: date,
        session_key: Optional[str] = None,
        origin: Optional[str] = None,
        currency: str = "USD",
        preferences: Optional[Dict[str, Any]] = None,
        notes: Optional[str] = None,
    ) -> Trip:
        """
        Create a new trip.
        
        Args:
            user_id: User identifier
            destinations: List of destination cities/countries
            budget: Total budget for trip
            start_date: Trip start date
            end_date: Trip end date
            session_key: Associated session key
            origin: Starting location
            currency: Budget currency
            preferences: User preferences (travel style, interests, etc.)
            notes: Additional notes
            
        Returns:
            Created Trip object
        """
        trip_id = self._generate_trip_id()
        
        trip = Trip(
            trip_id=trip_id,
            user_id=user_id,
            session_key=session_key,
            destinations=destinations,
            origin=origin,
            budget=budget,
            currency=currency,
            start_date=start_date,
            end_date=end_date,
            status=TripStatus.PLANNING,
            remaining_budget=budget,
            preferences=preferences or {},
            notes=notes,
        )
        
        async with get_db_session() as session:
            session.add(trip)
            await session.commit()
            await session.refresh(trip)
            logger.info(f"Created trip {trip_id} for user {user_id}")
            return trip
    
    async def get_trip_by_id(self, trip_id: str) -> Optional[Trip]:
        """
        Get trip by ID with all related bookings and itineraries.
        
        Args:
            trip_id: Trip identifier
            
        Returns:
            Trip object with relationships loaded, or None if not found
        """
        async with get_db_session() as session:
            query = (
                select(Trip)
                .options(
                    selectinload(Trip.flights),
                    selectinload(Trip.hotels),
                    selectinload(Trip.itineraries),
                )
                .where(Trip.trip_id == trip_id)
            )
            result = await session.execute(query)
            trip = result.scalar_one_or_none()
            
            if trip:
                # Detach from session to avoid lazy loading issues
                session.expunge(trip)
            
            return trip
    
    async def get_user_trips(
        self,
        user_id: str,
        status: Optional[TripStatus] = None,
        limit: int = 50,
    ) -> List[Trip]:
        """
        Get all trips for a user.
        
        Args:
            user_id: User identifier
            status: Filter by trip status (optional)
            limit: Maximum number of trips to return
            
        Returns:
            List of Trip objects
        """
        async with get_db_session() as session:
            query = (
                select(Trip)
                .where(Trip.user_id == user_id)
                .order_by(desc(Trip.created_at))
                .limit(limit)
            )
            
            if status:
                query = query.where(Trip.status == status)
            
            result = await session.execute(query)
            trips = result.scalars().all()
            
            # Detach from session
            for trip in trips:
                await session.expunge(trip)
            
            return list(trips)
    
    async def update_trip_status(
        self,
        trip_id: str,
        status: TripStatus,
    ) -> Optional[Trip]:
        """
        Update trip status.
        
        Args:
            trip_id: Trip identifier
            status: New status
            
        Returns:
            Updated Trip object, or None if not found
        """
        async with get_db_session() as session:
            query = select(Trip).where(Trip.trip_id == trip_id)
            result = await session.execute(query)
            trip = result.scalar_one_or_none()
            
            if trip:
                trip.status = status
                if status == TripStatus.BOOKED:
                    trip.booked_at = datetime.utcnow()
                await session.commit()
                await session.refresh(trip)
                logger.info(f"Updated trip {trip_id} status to {status.value}")
                return trip
            
            return None
    
    async def update_trip_budget(
        self,
        trip_id: str,
        total_cost: float,
        remaining_budget: Optional[float] = None,
    ) -> Optional[Trip]:
        """
        Update trip cost and remaining budget.
        
        Args:
            trip_id: Trip identifier
            total_cost: Total cost spent
            remaining_budget: Remaining budget (calculated if not provided)
            
        Returns:
            Updated Trip object, or None if not found
        """
        async with get_db_session() as session:
            query = select(Trip).where(Trip.trip_id == trip_id)
            result = await session.execute(query)
            trip = result.scalar_one_or_none()
            
            if trip:
                trip.total_cost = total_cost
                trip.remaining_budget = remaining_budget if remaining_budget is not None else (trip.budget - total_cost)
                await session.commit()
                await session.refresh(trip)
                logger.info(f"Updated trip {trip_id} budget: cost={total_cost}, remaining={trip.remaining_budget}")
                return trip
            
            return None
    
    async def save_flight_booking(
        self,
        trip_id: str,
        origin: str,
        destination: str,
        departure_date: datetime,
        price: float,
        passengers: int = 1,
        airline: Optional[str] = None,
        flight_number: Optional[str] = None,
        arrival_date: Optional[datetime] = None,
        return_date: Optional[datetime] = None,
        origin_airport: Optional[str] = None,
        destination_airport: Optional[str] = None,
        cabin_class: str = "economy",
        stops: int = 0,
        duration: Optional[str] = None,
        booking_details: Optional[Dict[str, Any]] = None,
        currency: str = "USD",
    ) -> Optional[FlightBooking]:
        """
        Save a flight booking.
        
        Args:
            trip_id: Associated trip ID
            origin: Origin city/airport
            destination: Destination city/airport
            departure_date: Departure date and time
            price: Total price
            passengers: Number of passengers
            airline: Airline name
            flight_number: Flight number
            arrival_date: Arrival date and time
            return_date: Return flight date (if round-trip)
            origin_airport: Origin IATA code
            destination_airport: Destination IATA code
            cabin_class: Cabin class (economy, business, first)
            stops: Number of stops
            duration: Flight duration
            booking_details: Full booking details as JSON
            currency: Price currency
            
        Returns:
            Created FlightBooking object, or None if trip not found
        """
        async with get_db_session() as session:
            # Verify trip exists
            trip_query = select(Trip).where(Trip.trip_id == trip_id)
            trip_result = await session.execute(trip_query)
            trip = trip_result.scalar_one_or_none()
            
            if not trip:
                logger.error(f"Trip {trip_id} not found")
                return None
            
            booking_ref = self._generate_booking_reference("FL")
            
            flight = FlightBooking(
                booking_reference=booking_ref,
                trip_id=trip.id,
                airline=airline,
                flight_number=flight_number,
                origin=origin,
                destination=destination,
                origin_airport=origin_airport,
                destination_airport=destination_airport,
                departure_date=departure_date,
                arrival_date=arrival_date,
                return_date=return_date,
                passengers=passengers,
                cabin_class=cabin_class,
                price=price,
                currency=currency,
                stops=stops,
                duration=duration,
                booking_details=booking_details,
                status=BookingStatus.PENDING,
            )
            
            session.add(flight)
            await session.commit()
            await session.refresh(flight)
            logger.info(f"Created flight booking {booking_ref} for trip {trip_id}")
            return flight
    
    async def save_hotel_booking(
        self,
        trip_id: str,
        hotel_name: str,
        location: str,
        city: str,
        check_in_date: date,
        check_out_date: date,
        total_price: float,
        rooms: int = 1,
        guests: int = 1,
        hotel_chain: Optional[str] = None,
        country: Optional[str] = None,
        address: Optional[str] = None,
        room_type: Optional[str] = None,
        price_per_night: Optional[float] = None,
        amenities: Optional[List[str]] = None,
        rating: Optional[float] = None,
        review_score: Optional[float] = None,
        booking_details: Optional[Dict[str, Any]] = None,
        currency: str = "USD",
    ) -> Optional[HotelBooking]:
        """
        Save a hotel booking.
        
        Args:
            trip_id: Associated trip ID
            hotel_name: Hotel name
            location: Location description
            city: City name
            check_in_date: Check-in date
            check_out_date: Check-out date
            total_price: Total price
            rooms: Number of rooms
            guests: Number of guests
            hotel_chain: Hotel chain name
            country: Country
            address: Full address
            room_type: Room type
            price_per_night: Price per night
            amenities: List of amenities
            rating: Hotel rating (0-5)
            review_score: Review score
            booking_details: Full booking details as JSON
            currency: Price currency
            
        Returns:
            Created HotelBooking object, or None if trip not found
        """
        async with get_db_session() as session:
            # Verify trip exists
            trip_query = select(Trip).where(Trip.trip_id == trip_id)
            trip_result = await session.execute(trip_query)
            trip = trip_result.scalar_one_or_none()
            
            if not trip:
                logger.error(f"Trip {trip_id} not found")
                return None
            
            nights = (check_out_date - check_in_date).days
            booking_ref = self._generate_booking_reference("HT")
            
            hotel = HotelBooking(
                booking_reference=booking_ref,
                trip_id=trip.id,
                hotel_name=hotel_name,
                hotel_chain=hotel_chain,
                location=location,
                city=city,
                country=country,
                address=address,
                check_in_date=check_in_date,
                check_out_date=check_out_date,
                nights=nights,
                rooms=rooms,
                room_type=room_type,
                guests=guests,
                price_per_night=price_per_night,
                total_price=total_price,
                currency=currency,
                amenities=amenities,
                rating=rating,
                review_score=review_score,
                booking_details=booking_details,
                status=BookingStatus.PENDING,
            )
            
            session.add(hotel)
            await session.commit()
            await session.refresh(hotel)
            logger.info(f"Created hotel booking {booking_ref} for trip {trip_id}")
            return hotel
    
    async def save_itinerary(
        self,
        trip_id: str,
        day_number: int,
        date: date,
        activities: List[Dict[str, Any]],
        title: Optional[str] = None,
        description: Optional[str] = None,
        highlights: Optional[List[str]] = None,
        estimated_cost: Optional[float] = None,
        weather: Optional[Dict[str, Any]] = None,
        notes: Optional[str] = None,
    ) -> Optional[Itinerary]:
        """
        Save or update a day's itinerary.
        
        Args:
            trip_id: Associated trip ID
            day_number: Day number (1, 2, 3, ...)
            date: Date of the day
            activities: List of activities with time, location, etc.
            title: Day title
            description: Day description
            highlights: List of highlights
            estimated_cost: Estimated cost for the day
            weather: Weather forecast
            notes: Additional notes
            
        Returns:
            Created/Updated Itinerary object, or None if trip not found
        """
        async with get_db_session() as session:
            # Verify trip exists
            trip_query = select(Trip).where(Trip.trip_id == trip_id)
            trip_result = await session.execute(trip_query)
            trip = trip_result.scalar_one_or_none()
            
            if not trip:
                logger.error(f"Trip {trip_id} not found")
                return None
            
            # Check if itinerary for this day already exists
            existing_query = select(Itinerary).where(
                and_(
                    Itinerary.trip_id == trip.id,
                    Itinerary.day_number == day_number,
                )
            )
            existing_result = await session.execute(existing_query)
            itinerary = existing_result.scalar_one_or_none()
            
            if itinerary:
                # Update existing
                itinerary.date = date
                itinerary.title = title
                itinerary.activities = activities
                itinerary.description = description
                itinerary.highlights = highlights
                itinerary.estimated_cost = estimated_cost
                itinerary.weather = weather
                itinerary.notes = notes
                logger.info(f"Updated itinerary day {day_number} for trip {trip_id}")
            else:
                # Create new
                itinerary = Itinerary(
                    trip_id=trip.id,
                    day_number=day_number,
                    date=date,
                    title=title,
                    activities=activities,
                    description=description,
                    highlights=highlights,
                    estimated_cost=estimated_cost,
                    weather=weather,
                    notes=notes,
                )
                session.add(itinerary)
                logger.info(f"Created itinerary day {day_number} for trip {trip_id}")
            
            await session.commit()
            await session.refresh(itinerary)
            return itinerary
    
    async def confirm_booking(
        self,
        booking_reference: str,
        booking_type: str = "flight",
    ) -> bool:
        """
        Confirm a booking (flight or hotel).
        
        Args:
            booking_reference: Booking reference number
            booking_type: "flight" or "hotel"
            
        Returns:
            True if confirmed, False if not found
        """
        async with get_db_session() as session:
            if booking_type.lower() == "flight":
                query = select(FlightBooking).where(FlightBooking.booking_reference == booking_reference)
                result = await session.execute(query)
                booking = result.scalar_one_or_none()
            else:
                query = select(HotelBooking).where(HotelBooking.booking_reference == booking_reference)
                result = await session.execute(query)
                booking = result.scalar_one_or_none()
            
            if booking:
                booking.status = BookingStatus.CONFIRMED
                booking.confirmed_at = datetime.utcnow()
                await session.commit()
                logger.info(f"Confirmed {booking_type} booking {booking_reference}")
                return True
            
            return False
    
    async def cancel_booking(
        self,
        booking_reference: str,
        booking_type: str = "flight",
    ) -> bool:
        """
        Cancel a booking (flight or hotel).
        
        Args:
            booking_reference: Booking reference number
            booking_type: "flight" or "hotel"
            
        Returns:
            True if cancelled, False if not found
        """
        async with get_db_session() as session:
            if booking_type.lower() == "flight":
                query = select(FlightBooking).where(FlightBooking.booking_reference == booking_reference)
                result = await session.execute(query)
                booking = result.scalar_one_or_none()
            else:
                query = select(HotelBooking).where(HotelBooking.booking_reference == booking_reference)
                result = await session.execute(query)
                booking = result.scalar_one_or_none()
            
            if booking:
                booking.status = BookingStatus.CANCELLED
                booking.cancelled_at = datetime.utcnow()
                await session.commit()
                logger.info(f"Cancelled {booking_type} booking {booking_reference}")
                return True
            
            return False
    
    async def delete_trip(self, trip_id: str) -> bool:
        """
        Delete a trip and all associated bookings/itineraries.
        
        Args:
            trip_id: Trip identifier
            
        Returns:
            True if deleted, False if not found
        """
        async with get_db_session() as session:
            query = select(Trip).where(Trip.trip_id == trip_id)
            result = await session.execute(query)
            trip = result.scalar_one_or_none()
            
            if trip:
                await session.delete(trip)
                await session.commit()
                logger.info(f"Deleted trip {trip_id}")
                return True
            
            return False
