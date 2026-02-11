"""
Travel Response Formatter for Telegram.

Formats travel information with rich markdown, emojis, and action buttons.
"""

from typing import Any, Dict, List, Optional
import json
import re
import hashlib
from datetime import datetime


class TravelResponseFormatter:
    """Format travel responses for enhanced Telegram display."""
    
    def __init__(self, base_url: str = "https://miniclaw.com"):
        """
        Initialize formatter.
        
        Args:
            base_url: Base URL for web UI deep links
        """
        self.base_url = base_url
    
    def format_travel_response(
        self,
        response: str,
        specialist_outputs: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format travel response with rich formatting and deep links.
        
        Args:
            response: Raw response text from travel specialist
            specialist_outputs: List of specialist tool outputs
        
        Returns:
            Dictionary with formatted text, parse_mode, and reply_markup
        """
        # Check if this is a travel response
        if not self._is_travel_response(response, specialist_outputs):
            return {
                'text': response,
                'parse_mode': 'Markdown'
            }
        
        # Extract travel data from specialist outputs
        flight_data = self._extract_flight_data(specialist_outputs)
        hotel_data = self._extract_hotel_data(specialist_outputs)
        weather_data = self._extract_weather_data(specialist_outputs)
        
        # Format the response with rich markdown
        formatted_text = self._format_rich_response(
            response,
            flight_data,
            hotel_data,
            weather_data
        )
        
        # Generate trip ID for deep linking
        trip_id = self._generate_trip_id(flight_data, hotel_data)
        
        # Create inline keyboard with action buttons
        keyboard = self._create_action_buttons(trip_id, flight_data, hotel_data)
        
        return {
            'text': formatted_text,
            'parse_mode': 'Markdown',
            'reply_markup': keyboard
        }
    
    def _is_travel_response(
        self,
        response: str,
        specialist_outputs: Optional[List[Dict[str, Any]]]
    ) -> bool:
        """Check if response is travel-related."""
        if not specialist_outputs:
            return False
        
        travel_indicators = [
            'flight_search', 'hotel_search', 'weather_forecast',
            'currency_convert', 'travel'
        ]
        
        for output in specialist_outputs:
            output_str = str(output).lower()
            if any(indicator in output_str for indicator in travel_indicators):
                return True
        
        return False
    
    def _extract_flight_data(
        self,
        specialist_outputs: Optional[List[Dict[str, Any]]]
    ) -> Optional[Dict[str, Any]]:
        """Extract flight search results from outputs."""
        if not specialist_outputs:
            return None
        
        for output in specialist_outputs:
            output_str = str(output)
            if 'flight_search' in output_str.lower():
                # Try to parse flight data
                try:
                    # Look for dictionary patterns
                    match = re.search(r'\{[^}]*success[^}]*\}', output_str, re.DOTALL)
                    if match:
                        data_str = match.group(0)
                        # Clean up the string
                        data_str = data_str.replace("'", '"')
                        data = json.loads(data_str)
                        if data.get('success'):
                            return data
                except:
                    pass
        
        return None
    
    def _extract_hotel_data(
        self,
        specialist_outputs: Optional[List[Dict[str, Any]]]
    ) -> Optional[Dict[str, Any]]:
        """Extract hotel search results from outputs."""
        if not specialist_outputs:
            return None
        
        for output in specialist_outputs:
            output_str = str(output)
            if 'hotel_search' in output_str.lower():
                try:
                    match = re.search(r'\{[^}]*success[^}]*\}', output_str, re.DOTALL)
                    if match:
                        data_str = match.group(0)
                        data_str = data_str.replace("'", '"')
                        data = json.loads(data_str)
                        if data.get('success'):
                            return data
                except:
                    pass
        
        return None
    
    def _extract_weather_data(
        self,
        specialist_outputs: Optional[List[Dict[str, Any]]]
    ) -> Optional[Dict[str, Any]]:
        """Extract weather forecast from outputs."""
        if not specialist_outputs:
            return None
        
        for output in specialist_outputs:
            output_str = str(output)
            if 'weather_forecast' in output_str.lower():
                try:
                    match = re.search(r'\{[^}]*success[^}]*\}', output_str, re.DOTALL)
                    if match:
                        data_str = match.group(0)
                        data_str = data_str.replace("'", '"')
                        data = json.loads(data_str)
                        if data.get('success'):
                            return data
                except:
                    pass
        
        return None
    
    def _format_rich_response(
        self,
        base_response: str,
        flight_data: Optional[Dict],
        hotel_data: Optional[Dict],
        weather_data: Optional[Dict]
    ) -> str:
        """Format response with rich markdown and emojis."""
        output_lines = []
        
        # Header
        output_lines.append("🧳 *Travel Plan Ready!*\n")
        
        # Flights section
        if flight_data and flight_data.get('offers'):
            output_lines.append("✈️ *Flight Options*")
            offers = flight_data['offers'][:3]  # Top 3 offers
            
            for i, offer in enumerate(offers, 1):
                price = offer.get('price', {})
                total = price.get('total', 0)
                currency = price.get('currency', 'USD')
                
                # Handle both mock and real data formats
                if 'departure_time' in offer:
                    # Mock data format
                    output_lines.append(
                        f"{i}. `{total} {currency}` • "
                        f"{offer.get('carrier', 'N/A')} • "
                        f"{offer.get('departure_time', '')} → {offer.get('arrival_time', '')} • "
                        f"⏱ {offer.get('duration', 'N/A')}"
                    )
                else:
                    # Real Amadeus format
                    carrier = offer.get('validating_carrier', 'N/A')
                    output_lines.append(f"{i}. `{total} {currency}` • {carrier}")
                
            output_lines.append("")
        
        # Hotels section
        if hotel_data and hotel_data.get('hotels'):
            output_lines.append("🏨 *Hotel Options*")
            hotels = hotel_data['hotels'][:3]  # Top 3 hotels
            
            for i, hotel in enumerate(hotels, 1):
                name = hotel.get('name', 'Hotel')
                price = hotel.get('price', {})
                total = price.get('total', 0)
                currency = price.get('currency', 'USD')
                rating = hotel.get('rating', 0)
                stars = "⭐" * int(rating) if rating else ""
                
                output_lines.append(
                    f"{i}. *{name}* {stars}\n"
                    f"   `{total} {currency}/night`"
                )
            
            output_lines.append("")
        
        # Weather section
        if weather_data and weather_data.get('forecast'):
            forecast = weather_data['forecast'][:3]  # Next 3 days
            output_lines.append("🌤️ *Weather Forecast*")
            
            for day in forecast:
                date = day.get('date', '')
                high = day.get('temp_high', '')
                low = day.get('temp_low', '')
                conditions = day.get('conditions', '')
                
                output_lines.append(f"• {date}: {high}°/{low}° • {conditions}")
            
            output_lines.append("")
        
        # Total cost estimate (if available)
        if flight_data and hotel_data:
            flight_price = flight_data.get('offers', [{}])[0].get('price', {}).get('total', 0)
            nights = 3  # Default
            hotel_price = hotel_data.get('hotels', [{}])[0].get('price', {}).get('total', 0) * nights
            total = flight_price + hotel_price
            
            output_lines.append(f"💰 *Estimated Total*: `${total:.2f} USD`\n")
        
        # Add base response if it contains useful info
        if base_response and len(base_response) < 500:
            output_lines.append("📝 " + base_response.strip())
        
        # Footer with call to action
        output_lines.append("\n_Tap 'View Details' below to see full itinerary and book._")
        
        return "\n".join(output_lines)
    
    def _generate_trip_id(
        self,
        flight_data: Optional[Dict],
        hotel_data: Optional[Dict]
    ) -> str:
        """Generate unique trip ID for deep linking."""
        # Create hash from trip data
        trip_str = str({
            'flight': flight_data,
            'hotel': hotel_data,
            'timestamp': datetime.now().isoformat()
        })
        
        trip_hash = hashlib.md5(trip_str.encode()).hexdigest()[:8]
        return f"trip_{trip_hash}"
    
    def _create_action_buttons(
        self,
        trip_id: str,
        flight_data: Optional[Dict],
        hotel_data: Optional[Dict]
    ) -> Dict[str, Any]:
        """Create inline keyboard with action buttons."""
        buttons = []
        
        # View details button (always present)
        buttons.append([{
            'text': '🔍 View Full Details',
            'url': f"{self.base_url}/travel/trip/{trip_id}"
        }])
        
        # Booking buttons
        if flight_data or hotel_data:
            row = []
            
            if flight_data:
                row.append({
                    'text': '✈️ Book Flight',
                    'url': f"{self.base_url}/travel/book/flight/{trip_id}"
                })
            
            if hotel_data:
                row.append({
                    'text': '🏨 Book Hotel',
                    'url': f"{self.base_url}/travel/book/hotel/{trip_id}"
                })
            
            if row:
                buttons.append(row)
        
        # Modify search button
        buttons.append([{
            'text': '🔄 Modify Search',
            'callback_data': f"modify_trip_{trip_id}"
        }])
        
        return {
            'inline_keyboard': buttons
        }
