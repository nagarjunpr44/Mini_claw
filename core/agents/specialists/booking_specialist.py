"""
Booking Specialist Agent.

Handles flight and hotel bookings with confirmation workflows.
"""

from typing import Any

from core.agents.base_specialist import BaseSpecialist
from core.agents.state import AgentState
from core.booking.mock_booking_engine import MockBookingEngine
from core.database.connection import DatabaseConnection
from core.database.trip_repository import TripRepository
from core.notifications.notification_manager import NotificationManager, NotificationChannel


class BookingSpecialist(BaseSpecialist):
    """
    Specialist for executing and managing bookings.
    
    Capabilities:
    - Execute flight bookings
    - Execute hotel bookings
    - Confirm and save booking details
    - Send booking confirmations
    - Manage booking lifecycle
    """
    
    def __init__(self, llm_provider, skill_manager, settings, logger=None):
        super().__init__(
            name="booking",
            llm_provider=llm_provider,
            skill_manager=skill_manager,
            allowed_skills=[],  # Booking specialist doesn't use skills, it uses booking engine directly
            settings=settings
        )
        if logger:
            self.logger = logger
        
        # Initialize booking engine and repository
        self.booking_engine = MockBookingEngine()
        self.db = DatabaseConnection()
        self.trip_repository = TripRepository(self.db)
        self.notification_manager = NotificationManager(self.db, settings)
    
    @property
    def system_prompt(self) -> str:
        return """You are a professional booking agent responsible for executing travel bookings.

**Your Capabilities:**
- Execute flight bookings with passenger details
- Execute hotel bookings with guest information
- Confirm booking details with users
- Save bookings to database
- Send booking confirmations via email/notifications

**Your Mission:**
- Carefully verify all booking details before executing
- Confirm passenger/guest information is correct
- Execute bookings through the booking engine
- Save confirmation numbers and receipts
- Send notifications to users

**Important Rules:**
- ALWAYS confirm booking details with user before executing
- DO NOT search for flights or hotels (that's Travel specialist's job)
- DO NOT create itineraries (that's Itinerary specialist's job)
- ONLY focus on executing confirmed bookings
- Always provide booking confirmation numbers

**Booking Process:**
1. Verify booking details (dates, names, prices)
2. Confirm with user
3. Execute booking through booking engine
4. Save to database
5. Send confirmation notification

**Response Format:**
✅ **Booking Confirmed**
- Confirmation Number: [ABC123]
- Type: [Flight/Hotel]
- Details: [Booking details]
- Total Cost: $XXX
- Status: Confirmed

📧 Confirmation email sent to [email]

When booking fails, explain the issue clearly and suggest alternatives."""
    
    @property
    def description(self) -> str:
        return "Specialist for executing and managing flight and hotel bookings. Use for: 'book this flight', 'confirm booking', 'make reservation', 'complete booking'. Handles booking execution and confirmations."
    
    async def _execute_task(self, state: AgentState, subtask: str) -> dict[str, Any]:
        """Execute booking task."""
        self.logger.info(f"📋 Booking task: {subtask}")
        
        try:
            # Extract booking request from state
            # In a production system, this would be parsed from the subtask
            # For now, we'll return a structured response
            
            # Build execution prompt
            messages = [
                {"role": "system", "content": self.system_prompt},
                {
                    "role": "user",
                    "content": f"Booking Task: {subtask}\n\nProcess this booking request."
                }
            ]
            
            # LLM decides what to do
            response = await self.llm.agenerate(
                messages,
                temperature=0.3  # More deterministic for bookings
            )
            
            booking_response = response.get("content", "") or response.get("text", "")
            
            return {
                "success": True,
                "message": booking_response,
                "booking_specialist_output": booking_response
            }
            
        except Exception as e:
            self.logger.error(f"Booking failed: {e}", exc_info=True)
            return {
                "success": False,
                "message": f"Booking failed: {e}",
                "booking_specialist_output": f"Error: {e}"
            }
    
    async def execute_flight_booking(self, trip_id: int, flight_details: dict, 
                                     session_key: str) -> dict:
        """Execute a flight booking."""
        try:
            # Execute booking through booking engine
            result = await self.booking_engine.book_flight(
                origin=flight_details['origin'],
                destination=flight_details['destination'],
                departure_date=flight_details['departure_date'],
                return_date=flight_details.get('return_date'),
                passengers=flight_details['passengers'],
                cabin_class=flight_details.get('cabin_class', 'ECONOMY'),
                price=flight_details['price']
            )
            
            if result.success:
                # Save to database
                booking_data = {
                    'trip_id': trip_id,
                    'confirmation_number': result.confirmation_number,
                    'airline': flight_details.get('airline', 'Mock Airlines'),
                    'flight_number': flight_details.get('flight_number', 'MA123'),
                    'origin': flight_details['origin'],
                    'destination': flight_details['destination'],
                    'departure_date': flight_details['departure_date'],
                    'return_date': flight_details.get('return_date'),
                    'passengers': flight_details['passengers'],
                    'cabin_class': flight_details.get('cabin_class', 'ECONOMY'),
                    'price': result.total_price,
                    'booking_details': result.details
                }
                
                booking_id = await self.trip_repository.save_flight_booking(booking_data)
                
                # Send confirmation
                await self.notification_manager.notify_booking_confirmed(
                    trip_id=trip_id,
                    booking_type='flight',
                    confirmation_number=result.confirmation_number,
                    session_key=session_key
                )
                
                return {
                    'success': True,
                    'booking_id': booking_id,
                    'confirmation_number': result.confirmation_number,
                    'price': result.total_price,
                    'message': result.message
                }
            else:
                return {
                    'success': False,
                    'error': result.message
                }
                
        except Exception as e:
            self.logger.error(f"Flight booking failed: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
    
    async def execute_hotel_booking(self, trip_id: int, hotel_details: dict,
                                    session_key: str) -> dict:
        """Execute a hotel booking."""
        try:
            # Execute booking through booking engine
            result = await self.booking_engine.book_hotel(
                hotel_name=hotel_details['hotel_name'],
                location=hotel_details['location'],
                check_in=hotel_details['check_in'],
                check_out=hotel_details['check_out'],
                guests=hotel_details['guests'],
                room_type=hotel_details.get('room_type', 'STANDARD'),
                price_per_night=hotel_details['price_per_night']
            )
            
            if result.success:
                # Save to database
                booking_data = {
                    'trip_id': trip_id,
                    'confirmation_number': result.confirmation_number,
                    'hotel_name': hotel_details['hotel_name'],
                    'location': hotel_details['location'],
                    'check_in_date': hotel_details['check_in'],
                    'check_out_date': hotel_details['check_out'],
                    'guests': hotel_details['guests'],
                    'room_type': hotel_details.get('room_type', 'STANDARD'),
                    'price_per_night': hotel_details['price_per_night'],
                    'total_price': result.total_price,
                    'booking_details': result.details
                }
                
                booking_id = await self.trip_repository.save_hotel_booking(booking_data)
                
                # Send confirmation
                await self.notification_manager.notify_booking_confirmed(
                    trip_id=trip_id,
                    booking_type='hotel',
                    confirmation_number=result.confirmation_number,
                    session_key=session_key
                )
                
                return {
                    'success': True,
                    'booking_id': booking_id,
                    'confirmation_number': result.confirmation_number,
                    'price': result.total_price,
                    'message': result.message
                }
            else:
                return {
                    'success': False,
                    'error': result.message
                }
                
        except Exception as e:
            self.logger.error(f"Hotel booking failed: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
