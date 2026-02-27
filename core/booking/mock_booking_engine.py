"""
Mock booking engine that simulates realistic booking flows.
Generates booking references, handles success/failure scenarios, and calculates pricing.
"""

import asyncio
import logging
import random
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, Literal
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class BookingResult:
    """Result of a booking operation."""
    success: bool
    booking_reference: Optional[str] = None
    confirmation_number: Optional[str] = None
    total_price: float = 0.0
    currency: str = "USD"
    taxes_and_fees: float = 0.0
    booking_details: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    processing_time: float = 0.0  # seconds


class MockBookingEngine:
    """
    Simulates realistic booking operations for flights and hotels.
    
    Features:
    - Generates realistic booking references
    - Simulates processing delays (1-3 seconds)
    - Random success rate (98% success by default)
    - Calculates taxes and fees
    - Provides detailed booking confirmations
    """
    
    def __init__(
        self,
        success_rate: float = 0.98,
        min_delay: float = 1.0,
        max_delay: float = 3.0,
        tax_rate: float = 0.10,
        booking_fee: float = 5.0,
    ):
        """
        Initialize mock booking engine.
        
        Args:
            success_rate: Probability of successful booking (0.0 - 1.0)
            min_delay: Minimum processing delay in seconds
            max_delay: Maximum processing delay in seconds
            tax_rate: Tax rate percentage (e.g., 0.10 for 10%)
            booking_fee: Fixed booking fee per transaction
        """
        self.success_rate = success_rate
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.tax_rate = tax_rate
        self.booking_fee = booking_fee
    
    def _generate_booking_reference(
        self,
        booking_type: Literal["flight", "hotel"] = "flight"
    ) -> str:
        """Generate a realistic booking reference."""
        prefix = "FL" if booking_type == "flight" else "HT"
        unique_id = uuid.uuid4().hex[:10].upper()
        return f"{prefix}-{unique_id}"
    
    def _generate_confirmation_number(self) -> str:
        """Generate a 6-character confirmation code."""
        chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # Exclude confusing chars
        return ''.join(random.choices(chars, k=6))
    
    def _calculate_taxes_and_fees(self, base_price: float) -> float:
        """Calculate taxes and fees based on base price."""
        tax_amount = base_price * self.tax_rate
        return tax_amount + self.booking_fee
    
    def _should_succeed(self) -> bool:
        """Determine if booking should succeed based on success rate."""
        return random.random() < self.success_rate
    
    async def _simulate_processing(self) -> None:
        """Simulate booking processing time."""
        delay = random.uniform(self.min_delay, self.max_delay)
        await asyncio.sleep(delay)
    
    async def book_flight(
        self,
        flight_data: Dict[str, Any],
        price: float,
        currency: str = "USD",
    ) -> BookingResult:
        """
        Simulate flight booking.
        
        Args:
            flight_data: Flight details (origin, destination, dates, passengers, etc.)
            price: Base flight price
            currency: Price currency
            
        Returns:
            BookingResult with booking details or error
        """
        start_time = datetime.utcnow()
        
        logger.info(f"Processing flight booking: {flight_data.get('origin')} -> {flight_data.get('destination')}")
        
        # Simulate processing
        await self._simulate_processing()
        
        # Determine if booking succeeds
        if not self._should_succeed():
            error_messages = [
                "Seats no longer available at this price. Please search again.",
                "Payment processing failed. Please try again.",
                "Flight is now fully booked. Please select an alternative.",
                "Booking timeout. Please refresh and try again.",
            ]
            error = random.choice(error_messages)
            logger.warning(f"Flight booking failed: {error}")
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            return BookingResult(
                success=False,
                error_message=error,
                processing_time=processing_time,
            )
        
        # Generate booking details
        booking_ref = self._generate_booking_reference("flight")
        confirmation = self._generate_confirmation_number()
        taxes_and_fees = self._calculate_taxes_and_fees(price)
        total = price + taxes_and_fees
        
        booking_details = {
            "booking_reference": booking_ref,
            "confirmation_number": confirmation,
            "booking_type": "flight",
            "flight_info": flight_data,
            "base_price": price,
            "taxes": price * self.tax_rate,
            "booking_fee": self.booking_fee,
            "tax_breakdown": {
                "federal_tax": round(price * 0.05, 2),
                "state_tax": round(price * 0.03, 2),
                "airport_fees": round(price * 0.02, 2),
                "booking_fee": self.booking_fee,
            },
            "total_price": round(total, 2),
            "currency": currency,
            "booked_at": datetime.utcnow().isoformat(),
            "status": "confirmed",
            "is_mock": True,
            "cancellation_policy": "Free cancellation within 24 hours",
            "check_in_info": "Online check-in opens 24 hours before departure",
        }
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info(f"Flight booking successful: {booking_ref} (${total:.2f})")
        
        return BookingResult(
            success=True,
            booking_reference=booking_ref,
            confirmation_number=confirmation,
            total_price=round(total, 2),
            currency=currency,
            taxes_and_fees=round(taxes_and_fees, 2),
            booking_details=booking_details,
            processing_time=processing_time,
        )
    
    async def book_hotel(
        self,
        hotel_data: Dict[str, Any],
        price: float,
        currency: str = "USD",
    ) -> BookingResult:
        """
        Simulate hotel booking.
        
        Args:
            hotel_data: Hotel details (name, location, dates, rooms, etc.)
            price: Base hotel price
            currency: Price currency
            
        Returns:
            BookingResult with booking details or error
        """
        start_time = datetime.utcnow()
        
        logger.info(f"Processing hotel booking: {hotel_data.get('hotel_name')} in {hotel_data.get('city')}")
        
        # Simulate processing
        await self._simulate_processing()
        
        # Determine if booking succeeds
        if not self._should_succeed():
            error_messages = [
                "Rooms no longer available for these dates. Please search again.",
                "Payment processing failed. Please try again.",
                "Hotel is fully booked. Please select an alternative.",
                "Booking timeout. Please refresh and try again.",
            ]
            error = random.choice(error_messages)
            logger.warning(f"Hotel booking failed: {error}")
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            return BookingResult(
                success=False,
                error_message=error,
                processing_time=processing_time,
            )
        
        # Generate booking details
        booking_ref = self._generate_booking_reference("hotel")
        confirmation = self._generate_confirmation_number()
        taxes_and_fees = self._calculate_taxes_and_fees(price)
        total = price + taxes_and_fees
        
        # Calculate resort/hotel fees (common in hotels)
        resort_fee = price * 0.05 if hotel_data.get('resort_fee', False) else 0
        total += resort_fee
        
        booking_details = {
            "booking_reference": booking_ref,
            "confirmation_number": confirmation,
            "booking_type": "hotel",
            "hotel_info": hotel_data,
            "base_price": price,
            "taxes": price * self.tax_rate,
            "booking_fee": self.booking_fee,
            "resort_fee": round(resort_fee, 2),
            "tax_breakdown": {
                "hotel_tax": round(price * 0.08, 2),
                "city_tax": round(price * 0.02, 2),
                "booking_fee": self.booking_fee,
                "resort_fee": round(resort_fee, 2),
            },
            "total_price": round(total, 2),
            "currency": currency,
            "booked_at": datetime.utcnow().isoformat(),
            "status": "confirmed",
            "is_mock": True,
            "cancellation_policy": "Free cancellation up to 48 hours before check-in",
            "check_in_time": "15:00",
            "check_out_time": "11:00",
            "special_instructions": "Early check-in subject to availability",
        }
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info(f"Hotel booking successful: {booking_ref} (${total:.2f})")
        
        return BookingResult(
            success=True,
            booking_reference=booking_ref,
            confirmation_number=confirmation,
            total_price=round(total, 2),
            currency=currency,
            taxes_and_fees=round(taxes_and_fees + resort_fee, 2),
            booking_details=booking_details,
            processing_time=processing_time,
        )
    
    async def cancel_booking(
        self,
        booking_reference: str,
        booking_type: Literal["flight", "hotel"] = "flight",
    ) -> Dict[str, Any]:
        """
        Simulate booking cancellation.
        
        Args:
            booking_reference: Booking reference to cancel
            booking_type: Type of booking
            
        Returns:
            Cancellation result
        """
        logger.info(f"Processing cancellation for {booking_reference}")
        
        # Simulate processing
        await asyncio.sleep(random.uniform(0.5, 1.5))
        
        # Most cancellations succeed
        if random.random() < 0.95:
            refund_amount = random.uniform(50, 500)  # Mock refund amount
            
            return {
                "success": True,
                "booking_reference": booking_reference,
                "status": "cancelled",
                "cancelled_at": datetime.utcnow().isoformat(),
                "refund_amount": round(refund_amount, 2),
                "refund_currency": "USD",
                "refund_method": "Original payment method",
                "refund_timeline": "5-7 business days",
                "cancellation_fee": 0.0,
            }
        else:
            return {
                "success": False,
                "booking_reference": booking_reference,
                "error": "Cancellation window has passed. Please contact support.",
            }
    
    async def modify_booking(
        self,
        booking_reference: str,
        modifications: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Simulate booking modification.
        
        Args:
            booking_reference: Booking reference to modify
            modifications: Requested changes
            
        Returns:
            Modification result
        """
        logger.info(f"Processing modification for {booking_reference}: {modifications}")
        
        # Simulate processing
        await asyncio.sleep(random.uniform(1.0, 2.5))
        
        # Most modifications succeed
        if random.random() < 0.90:
            change_fee = random.uniform(25, 75)
            
            return {
                "success": True,
                "booking_reference": booking_reference,
                "modifications": modifications,
                "status": "modified",
                "modified_at": datetime.utcnow().isoformat(),
                "change_fee": round(change_fee, 2),
                "price_difference": round(random.uniform(-50, 100), 2),
                "new_confirmation": self._generate_confirmation_number(),
            }
        else:
            return {
                "success": False,
                "booking_reference": booking_reference,
                "error": "Requested changes not available. Please contact support.",
            }
