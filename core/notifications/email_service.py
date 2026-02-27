"""
Email service for sending booking confirmations and trip notifications.
Uses SendGrid API with fallback to console logging.
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)


class EmailService:
    """
    Email service for sending trip-related notifications.
    Uses SendGrid when API key is available, otherwise logs to console.
    """
    
    def __init__(self, sendgrid_api_key: Optional[str] = None, from_email: str = "noreply@miniclaw.ai"):
        """
        Initialize email service.
        
        Args:
            sendgrid_api_key: SendGrid API key (optional)
            from_email: From email address
        """
        self.sendgrid_api_key = sendgrid_api_key
        self.from_email = from_email
        self.sendgrid_client = None
        
        if sendgrid_api_key:
            try:
                from sendgrid import SendGridAPIClient
                self.sendgrid_client = SendGridAPIClient(sendgrid_api_key)
                logger.info("SendGrid email service initialized")
            except ImportError:
                logger.warning("SendGrid library not available. Emails will be logged only.")
            except Exception as e:
                logger.error(f"Failed to initialize SendGrid: {e}")
        else:
            logger.info("No SendGrid API key provided. Emails will be logged only.")
    
    async def send_booking_confirmation(
        self,
        to_email: str,
        user_name: str,
        trip_id: str,
        booking_reference: str,
        booking_type: str,
        booking_details: Dict[str, Any],
    ) -> bool:
        """
        Send booking confirmation email.
        
        Args:
            to_email: Recipient email address
            user_name: User's name
            trip_id: Trip identifier
            booking_reference: Booking reference number
            booking_type: "flight" or "hotel"
            booking_details: Full booking details
            
        Returns:
            True if sent successfully, False otherwise
        """
        subject = f"✈️ Booking Confirmed: {booking_reference}"
        
        # Generate HTML content
        html_content = self._generate_booking_confirmation_html(
            user_name, trip_id, booking_reference, booking_type, booking_details
        )
        
        # Generate plain text content
        text_content = self._generate_booking_confirmation_text(
            user_name, trip_id, booking_reference, booking_type, booking_details
        )
        
        return await self._send_email(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            text_content=text_content,
        )
    
    async def send_itinerary_email(
        self,
        to_email: str,
        user_name: str,
        trip_id: str,
        trip_details: Dict[str, Any],
        itinerary: List[Dict[str, Any]],
    ) -> bool:
        """
        Send complete trip itinerary email.
        
        Args:
            to_email: Recipient email address
            user_name: User's name
            trip_id: Trip identifier
            trip_details: Trip information
            itinerary: Day-by-day itinerary
            
        Returns:
            True if sent successfully, False otherwise
        """
        destinations = ", ".join(trip_details.get("destinations", []))
        subject = f"🗺️ Your Trip Itinerary: {destinations}"
        
        # Generate HTML content
        html_content = self._generate_itinerary_html(
            user_name, trip_id, trip_details, itinerary
        )
        
        # Generate plain text content
        text_content = self._generate_itinerary_text(
            user_name, trip_id, trip_details, itinerary
        )
        
        return await self._send_email(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            text_content=text_content,
        )
    
    async def send_cancellation_confirmation(
        self,
        to_email: str,
        user_name: str,
        booking_reference: str,
        cancellation_details: Dict[str, Any],
    ) -> bool:
        """
        Send booking cancellation confirmation.
        
        Args:
            to_email: Recipient email address
            user_name: User's name
            booking_reference: Cancelled booking reference
            cancellation_details: Cancellation information
            
        Returns:
            True if sent successfully, False otherwise
        """
        subject = f"❌ Booking Cancelled: {booking_reference}"
        
        html_content = self._generate_cancellation_html(
            user_name, booking_reference, cancellation_details
        )
        
        text_content = self._generate_cancellation_text(
            user_name, booking_reference, cancellation_details
        )
        
        return await self._send_email(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            text_content=text_content,
        )
    
    async def _send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: str,
    ) -> bool:
        """
        Send email via SendGrid or log to console.
        
        Args:
            to_email: Recipient email
            subject: Email subject
            html_content: HTML email body
            text_content: Plain text email body
            
        Returns:
            True if sent successfully, False otherwise
        """
        # If SendGrid is available, send real email
        if self.sendgrid_client:
            try:
                from sendgrid.helpers.mail import Mail, Email, To, Content
                
                message = Mail(
                    from_email=Email(self.from_email),
                    to_emails=To(to_email),
                    subject=subject,
                    plain_text_content=Content("text/plain", text_content),
                    html_content=Content("text/html", html_content),
                )
                
                response = self.sendgrid_client.send(message)
                
                if response.status_code in [200, 201, 202]:
                    logger.info(f"Email sent successfully to {to_email}: {subject}")
                    return True
                else:
                    logger.error(f"Failed to send email: {response.status_code} - {response.body}")
                    return False
                    
            except Exception as e:
                logger.error(f"Error sending email: {e}")
                return False
        
        # Fallback: Log email to console
        logger.info(f"""
========================================
MOCK EMAIL (SendGrid not configured)
========================================
To: {to_email}
From: {self.from_email}
Subject: {subject}

{text_content}
========================================
        """)
        
        return True
    
    def _generate_booking_confirmation_html(
        self,
        user_name: str,
        trip_id: str,
        booking_reference: str,
        booking_type: str,
        booking_details: Dict[str, Any],
    ) -> str:
        """Generate HTML content for booking confirmation."""
        total_price = booking_details.get("total_price", 0)
        currency = booking_details.get("currency", "USD")
        confirmation = booking_details.get("confirmation_number", "N/A")
        
        if booking_type == "flight":
            flight_info = booking_details.get("flight_info", {})
            details_section = f"""
            <h3>Flight Details</h3>
            <p><strong>Route:</strong> {flight_info.get('origin', 'N/A')} → {flight_info.get('destination', 'N/A')}</p>
            <p><strong>Departure:</strong> {flight_info.get('departure_date', 'N/A')}</p>
            <p><strong>Passengers:</strong> {flight_info.get('passengers', 1)}</p>
            <p><strong>Class:</strong> {flight_info.get('cabin_class', 'Economy').title()}</p>
            """
        else:  # hotel
            hotel_info = booking_details.get("hotel_info", {})
            details_section = f"""
            <h3>Hotel Details</h3>
            <p><strong>Hotel:</strong> {hotel_info.get('hotel_name', 'N/A')}</p>
            <p><strong>Location:</strong> {hotel_info.get('city', 'N/A')}</p>
            <p><strong>Check-in:</strong> {hotel_info.get('check_in_date', 'N/A')}</p>
            <p><strong>Check-out:</strong> {hotel_info.get('check_out_date', 'N/A')}</p>
            <p><strong>Rooms:</strong> {hotel_info.get('rooms', 1)}</p>
            """
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                .booking-ref {{ font-size: 24px; font-weight: bold; color: #667eea; margin: 20px 0; }}
                .price {{ font-size: 28px; font-weight: bold; color: #2d3748; margin: 20px 0; }}
                .footer {{ margin-top: 30px; text-align: center; color: #718096; font-size: 12px; }}
                .button {{ display: inline-block; padding: 12px 30px; background: #667eea; color: white; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🎉 Booking Confirmed!</h1>
                </div>
                <div class="content">
                    <p>Dear {user_name},</p>
                    <p>Your {booking_type} booking has been confirmed successfully!</p>
                    
                    <div class="booking-ref">
                        Booking Reference: {booking_reference}
                    </div>
                    
                    <p><strong>Confirmation Code:</strong> {confirmation}</p>
                    
                    {details_section}
                    
                    <div class="price">
                        Total: {currency} ${total_price:.2f}
                    </div>
                    
                    <p><strong>Trip ID:</strong> {trip_id}</p>
                    
                    <p><em>Note: This is a mock booking demonstration. No actual payment has been processed.</em></p>
                    
                    <p>Thank you for using MiniClaw AI Travel Assistant!</p>
                </div>
                <div class="footer">
                    <p>This is an automated message from MiniClaw. Do not reply to this email.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _generate_booking_confirmation_text(
        self,
        user_name: str,
        trip_id: str,
        booking_reference: str,
        booking_type: str,
        booking_details: Dict[str, Any],
    ) -> str:
        """Generate plain text content for booking confirmation."""
        total_price = booking_details.get("total_price", 0)
        currency = booking_details.get("currency", "USD")
        confirmation = booking_details.get("confirmation_number", "N/A")
        
        return f"""
BOOKING CONFIRMED!

Dear {user_name},

Your {booking_type} booking has been confirmed successfully!

Booking Reference: {booking_reference}
Confirmation Code: {confirmation}
Trip ID: {trip_id}

Total: {currency} ${total_price:.2f}

Note: This is a mock booking demonstration. No actual payment has been processed.

Thank you for using MiniClaw AI Travel Assistant!

---
This is an automated message from MiniClaw. Do not reply to this email.
        """.strip()
    
    def _generate_itinerary_html(
        self,
        user_name: str,
        trip_id: str,
        trip_details: Dict[str, Any],
        itinerary: List[Dict[str, Any]],
    ) -> str:
        """Generate HTML content for trip itinerary."""
        destinations = ", ".join(trip_details.get("destinations", []))
        start_date = trip_details.get("start_date", "N/A")
        end_date = trip_details.get("end_date", "N/A")
        
        itinerary_html = ""
        for day in itinerary:
            day_number = day.get("day_number", 0)
            date = day.get("date", "N/A")
            title = day.get("title", f"Day {day_number}")
            activities = day.get("activities", [])
            
            activities_html = ""
            for activity in activities:
                time = activity.get("time", "")
                name = activity.get("activity", "")
                location = activity.get("location", "")
                activities_html += f"<li><strong>{time}</strong> - {name} ({location})</li>"
            
            itinerary_html += f"""
            <div class="day">
                <h3>Day {day_number}: {title}</h3>
                <p><strong>Date:</strong> {date}</p>
                <ul>
                    {activities_html}
                </ul>
            </div>
            """
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 700px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f9f9f9; padding: 30px; }}
                .day {{ background: white; padding: 20px; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                .footer {{ margin-top: 30px; text-align: center; color: #718096; font-size: 12px; }}
                ul {{ list-style-type: none; padding: 0; }}
                li {{ padding: 8px 0; border-bottom: 1px solid #eee; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🗺️ Your Trip Itinerary</h1>
                    <h2>{destinations}</h2>
                </div>
                <div class="content">
                    <p>Dear {user_name},</p>
                   <p>Here's your complete trip itinerary:</p>
                    
                    <p><strong>Trip ID:</strong> {trip_id}</p>
                    <p><strong>Dates:</strong> {start_date} to {end_date}</p>
                    
                    {itinerary_html}
                    
                    <p style="margin-top: 30px;">Have a wonderful trip! 🌍✨</p>
                </div>
                <div class="footer">
                    <p>This is an automated message from MiniClaw. Do not reply to this email.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _generate_itinerary_text(
        self,
        user_name: str,
        trip_id: str,
        trip_details: Dict[str, Any],
        itinerary: List[Dict[str, Any]],
    ) -> str:
        """Generate plain text content for trip itinerary."""
        destinations = ", ".join(trip_details.get("destinations", []))
        start_date = trip_details.get("start_date", "N/A")
        end_date = trip_details.get("end_date", "N/A")
        
        itinerary_text = ""
        for day in itinerary:
            day_number = day.get("day_number", 0)
            date = day.get("date", "N/A")
            title = day.get("title", f"Day {day_number}")
            activities = day.get("activities", [])
            
            itinerary_text += f"\nDay {day_number}: {title} ({date})\n"
            itinerary_text += "-" * 50 + "\n"
            for activity in activities:
                time = activity.get("time", "")
                name = activity.get("activity", "")
                location = activity.get("location", "")
                itinerary_text += f"  {time} - {name} ({location})\n"
        
        return f"""
YOUR TRIP ITINERARY

Dear {user_name},

Here's your complete trip itinerary:

Trip ID: {trip_id}
Destinations: {destinations}
Dates: {start_date} to {end_date}

{itinerary_text}

Have a wonderful trip! 🌍✨

---
This is an automated message from MiniClaw. Do not reply to this email.
        """.strip()
    
    def _generate_cancellation_html(
        self,
        user_name: str,
        booking_reference: str,
        cancellation_details: Dict[str, Any],
    ) -> str:
        """Generate HTML content for cancellation confirmation."""
        refund = cancellation_details.get("refund_amount", 0)
        currency = cancellation_details.get("refund_currency", "USD")
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #e53e3e; color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>❌ Booking Cancelled</h1>
                </div>
                <div class="content">
                    <p>Dear {user_name},</p>
                    <p>Your booking has been cancelled successfully.</p>
                    
                    <p><strong>Booking Reference:</strong> {booking_reference}</p>
                    <p><strong>Refund Amount:</strong> {currency} ${refund:.2f}</p>
                    <p><strong>Refund Timeline:</strong> {cancellation_details.get('refund_timeline', '5-7 business days')}</p>
                    
                    <p>If you have any questions, please contact our support team.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _generate_cancellation_text(
        self,
        user_name: str,
        booking_reference: str,
        cancellation_details: Dict[str, Any],
    ) -> str:
        """Generate plain text content for cancellation confirmation."""
        refund = cancellation_details.get("refund_amount", 0)
        currency = cancellation_details.get("refund_currency", "USD")
        
        return f"""
BOOKING CANCELLED

Dear {user_name},

Your booking has been cancelled successfully.

Booking Reference: {booking_reference}
Refund Amount: {currency} ${refund:.2f}
Refund Timeline: {cancellation_details.get('refund_timeline', '5-7 business days')}

If you have any questions, please contact our support team.

---
This is an automated message from MiniClaw.
        """.strip()
