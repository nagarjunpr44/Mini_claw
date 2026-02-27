"""
Notification manager that coordinates email and in-app notifications.
Handles channel-aware notifications (email for web, in-app for Telegram/Discord).
"""

import logging
from typing import Dict, Any, Optional, List
from enum import Enum

from core.notifications.email_service import EmailService

logger = logging.getLogger(__name__)


class NotificationChannel(str, Enum):
    """Notification delivery channels."""
    EMAIL = "email"
    TELEGRAM = "telegram"
    DISCORD = "discord"
    WEB = "web"
    CLI = "cli"


class NotificationManager:
    """
    Manages notifications across different channels.
    Coordinates email service and in-app notifications.
    """
    
    def __init__(
        self,
        email_service: Optional[EmailService] = None,
        default_channel: NotificationChannel = NotificationChannel.EMAIL,
    ):
        """
        Initialize notification manager.
        
        Args:
            email_service: EmailService instance (created if not provided)
            default_channel: Default notification channel
        """
        self.email_service = email_service
        self.default_channel = default_channel
        self.notification_history: List[Dict[str, Any]] = []
    
    async def notify_booking_confirmed(
        self,
        user_id: str,
        channel: NotificationChannel,
        trip_id: str,
        booking_reference: str,
        booking_type: str,
        booking_details: Dict[str, Any],
        user_email: Optional[str] = None,
        user_name: Optional[str] = "Traveler",
    ) -> bool:
        """
        Send booking confirmation notification.
        
        Args:
            user_id: User identifier
            channel: Notification channel
            trip_id: Trip identifier
            booking_reference: Booking reference
            booking_type: "flight" or "hotel"
            booking_details: Full booking details
            user_email: User's email (required for email channel)
            user_name: User's name
            
        Returns:
            True if notification sent successfully
        """
        logger.info(f"Sending booking confirmation to user {user_id} via {channel.value}")
        
        # For email channel, use email service
        if channel == NotificationChannel.EMAIL and self.email_service and user_email:
            success = await self.email_service.send_booking_confirmation(
                to_email=user_email,
                user_name=user_name,
                trip_id=trip_id,
                booking_reference=booking_reference,
                booking_type=booking_type,
                booking_details=booking_details,
            )
            
            self._log_notification(
                user_id=user_id,
                channel=channel,
                type="booking_confirmation",
                booking_reference=booking_reference,
                success=success,
            )
            
            return success
        
        # For other channels, create formatted message
        message = self._format_booking_confirmation(
            booking_reference, booking_type, booking_details
        )
        
        # Log notification (actual channel delivery handled by platform plugins)
        self._log_notification(
            user_id=user_id,
            channel=channel,
            type="booking_confirmation",
            booking_reference=booking_reference,
            message=message,
            success=True,
        )
        
        logger.info(f"Booking confirmation notification prepared for {channel.value}")
        return True
    
    async def notify_itinerary_ready(
        self,
        user_id: str,
        channel: NotificationChannel,
        trip_id: str,
        trip_details: Dict[str, Any],
        itinerary: List[Dict[str, Any]],
        user_email: Optional[str] = None,
        user_name: Optional[str] = "Traveler",
    ) -> bool:
        """
        Send itinerary ready notification.
        
        Args:
            user_id: User identifier
            channel: Notification channel
            trip_id: Trip identifier
            trip_details: Trip information
            itinerary: Day-by-day itinerary
            user_email: User's email (for email channel)
            user_name: User's name
            
        Returns:
            True if notification sent successfully
        """
        logger.info(f"Sending itinerary notification to user {user_id} via {channel.value}")
        
        # For email channel, use email service
        if channel == NotificationChannel.EMAIL and self.email_service and user_email:
            success = await self.email_service.send_itinerary_email(
                to_email=user_email,
                user_name=user_name,
                trip_id=trip_id,
                trip_details=trip_details,
                itinerary=itinerary,
            )
            
            self._log_notification(
                user_id=user_id,
                channel=channel,
                type="itinerary_ready",
                trip_id=trip_id,
                success=success,
            )
            
            return success
        
        # For other channels, create formatted message
        message = self._format_itinerary_summary(trip_details, itinerary)
        
        self._log_notification(
            user_id=user_id,
            channel=channel,
            type="itinerary_ready",
            trip_id=trip_id,
            message=message,
            success=True,
        )
        
        logger.info(f"Itinerary notification prepared for {channel.value}")
        return True
    
    async def notify_booking_cancelled(
        self,
        user_id: str,
        channel: NotificationChannel,
        booking_reference: str,
        cancellation_details: Dict[str, Any],
        user_email: Optional[str] = None,
        user_name: Optional[str] = "Traveler",
    ) -> bool:
        """
        Send booking cancellation notification.
        
        Args:
            user_id: User identifier
            channel: Notification channel
            booking_reference: Cancelled booking reference
            cancellation_details: Cancellation information
            user_email: User's email (for email channel)
            user_name: User's name
            
        Returns:
            True if notification sent successfully
        """
        logger.info(f"Sending cancellation notification to user {user_id} via {channel.value}")
        
        # For email channel, use email service
        if channel == NotificationChannel.EMAIL and self.email_service and user_email:
            success = await self.email_service.send_cancellation_confirmation(
                to_email=user_email,
                user_name=user_name,
                booking_reference=booking_reference,
                cancellation_details=cancellation_details,
            )
            
            self._log_notification(
                user_id=user_id,
                channel=channel,
                type="booking_cancelled",
                booking_reference=booking_reference,
                success=success,
            )
            
            return success
        
        # For other channels
        message = self._format_cancellation_message(booking_reference, cancellation_details)
        
        self._log_notification(
            user_id=user_id,
            channel=channel,
            type="booking_cancelled",
            booking_reference=booking_reference,
            message=message,
            success=True,
        )
        
        logger.info(f"Cancellation notification prepared for {channel.value}")
        return True
    
    def _format_booking_confirmation(
        self,
        booking_reference: str,
        booking_type: str,
        booking_details: Dict[str, Any],
    ) -> str:
        """Format booking confirmation message for non-email channels."""
        total = booking_details.get("total_price", 0)
        currency = booking_details.get("currency", "USD")
        confirmation = booking_details.get("confirmation_number", "N/A")
        
        if booking_type == "flight":
            flight_info = booking_details.get("flight_info", {})
            return f"""
✈️ **Flight Booking Confirmed!**

**Booking Reference:** {booking_reference}
**Confirmation Code:** {confirmation}

**Route:** {flight_info.get('origin')} → {flight_info.get('destination')}
**Departure:** {flight_info.get('departure_date', 'N/A')}
**Passengers:** {flight_info.get('passengers', 1)}

**Total:** {currency} ${total:.2f}

*This is a mock booking. No actual payment has been processed.*
            """.strip()
        else:
            hotel_info = booking_details.get("hotel_info", {})
            return f"""
🏨 **Hotel Booking Confirmed!**

**Booking Reference:** {booking_reference}
**Confirmation Code:** {confirmation}

**Hotel:** {hotel_info.get('hotel_name')}
**Location:** {hotel_info.get('city')}
**Check-in:** {hotel_info.get('check_in_date')}
**Check-out:** {hotel_info.get('check_out_date')}

**Total:** {currency} ${total:.2f}

*This is a mock booking. No actual payment has been processed.*
            """.strip()
    
    def _format_itinerary_summary(
        self,
        trip_details: Dict[str, Any],
        itinerary: List[Dict[str, Any]],
    ) -> str:
        """Format itinerary summary for non-email channels."""
        destinations = ", ".join(trip_details.get("destinations", []))
        start_date = trip_details.get("start_date", "")
        end_date = trip_details.get("end_date", "")
        
        message = f"""
🗺️ **Your Trip Itinerary is Ready!**

**Destinations:** {destinations}
**Dates:** {start_date} to {end_date}
**Days:** {len(itinerary)}

        """.strip()
        
        for day in itinerary[:3]:  # Show first 3 days
            day_num = day.get("day_number", 0)
            title = day.get("title", f"Day {day_num}")
            message += f"\n\n**Day {day_num}: {title}**"
            activities = day.get("activities", [])[:3]  # First 3 activities
            for activity in activities:
                time = activity.get("time", "")
                name = activity.get("activity", "")
                message += f"\n  • {time} - {name}"
        
        if len(itinerary) > 3:
            message += f"\n\n... and {len(itinerary) - 3} more days!"
        
        message += "\n\n*View full itinerary for complete details.*"
        
        return message
    
    def _format_cancellation_message(
        self,
        booking_reference: str,
        cancellation_details: Dict[str, Any],
    ) -> str:
        """Format cancellation message for non-email channels."""
        refund = cancellation_details.get("refund_amount", 0)
        currency = cancellation_details.get("refund_currency", "USD")
        timeline = cancellation_details.get("refund_timeline", "5-7 business days")
        
        return f"""
❌ **Booking Cancelled**

**Booking Reference:** {booking_reference}
**Status:** Cancelled
**Refund:** {currency} ${refund:.2f}
**Refund Timeline:** {timeline}

Your refund will be processed to your original payment method.
        """.strip()
    
    def _log_notification(
        self,
        user_id: str,
        channel: NotificationChannel,
        type: str,
        success: bool,
        **kwargs
    ) -> None:
        """Log notification to history."""
        from datetime import datetime
        
        log_entry = {
            "user_id": user_id,
            "channel": channel.value,
            "type": type,
            "success": success,
            "timestamp": datetime.utcnow().isoformat(),
            **kwargs
        }
        
        self.notification_history.append(log_entry)
        
        # Keep only last 100 notifications in memory
        if len(self.notification_history) > 100:
            self.notification_history = self.notification_history[-100:]
    
    def get_notification_history(
        self,
        user_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Get recent notification history.
        
        Args:
            user_id: Filter by user ID (optional)
            limit: Maximum number of notifications to return
            
        Returns:
            List of notification log entries
        """
        history = self.notification_history
        
        if user_id:
            history = [n for n in history if n.get("user_id") == user_id]
        
        return history[-limit:]
