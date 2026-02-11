"""
MCP Travel Client.

Manages connections to travel-related MCP servers and provides
unified interface for flight, hotel, weather, and location services.
"""

import asyncio
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime, date

import httpx
from amadeus import Client as AmadeusClient, ResponseError


class MCPTravelClient:
    """
    MCP client for travel services integration.
    
    Provides unified interface to:
    - Amadeus (flights, hotels, airports)
    - Weather services
    - Currency conversion
    - Location services (geopy)
    """
    
    def __init__(self, amadeus_key: Optional[str] = None, amadeus_secret: Optional[str] = None):
        """Initialize MCP travel client."""
        self.logger = logging.getLogger("mcp_travel")
        self.amadeus_key = amadeus_key
        self.amadeus_secret = amadeus_secret
        self._amadeus_client: Optional[AmadeusClient] = None
        self._http_client: Optional[httpx.AsyncClient] = None
    
    async def initialize(self):
        """Initialize all connections."""
        try:
            # Initialize Amadeus if credentials provided
            if self.amadeus_key and self.amadeus_secret:
                self._amadeus_client = AmadeusClient(
                    client_id=self.amadeus_key,
                    client_secret=self.amadeus_secret
                )
                self.logger.info("Amadeus client initialized")
            else:
                self.logger.warning("Amadeus credentials not provided - flight search will use mock data")
            
            # Initialize HTTP client for weather/other APIs
            self._http_client = httpx.AsyncClient(timeout=30.0)
            self.logger.info("MCP Travel Client initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize MCP client: {e}")
            raise
    
    async def close(self):
        """Close all connections."""
        if self._http_client:
            await self._http_client.aclose()
            self.logger.info("MCP Travel Client closed")
    
    async def search_flights(
        self,
        origin: str,
        destination: str,
        departure_date: str,
        return_date: Optional[str] = None,
        adults: int = 1,
        max_results: int = 10,
        max_price: Optional[int] = None,
        nonstop_only: bool = False
    ) -> Dict[str, Any]:
        """
        Search for flights using Amadeus API.
        
        Args:
            origin: IATA airport code (e.g., 'LAX')
            destination: IATA airport code (e.g., 'JFK')
            departure_date: Departure date in YYYY-MM-DD format
            return_date: Optional return date for round trips
            adults: Number of adult passengers
            max_results: Maximum number of results to return
            max_price: Maximum price filter in USD
            nonstop_only: Show only nonstop flights
        
        Returns:
            Dictionary with flight offers and metadata
        """
        try:
            if not self._amadeus_client:
                # Return mock data if Amadeus not configured
                return self._get_mock_flight_data(origin, destination, departure_date, return_date)
            
            # Build search parameters
            search_params = {
                'originLocationCode': origin.upper(),
                'destinationLocationCode': destination.upper(),
                'departureDate': departure_date,
                'adults': adults,
                'max': max_results,
                'nonStop': nonstop_only
            }
            
            if return_date:
                search_params['returnDate'] = return_date
            
            if max_price:
                search_params['maxPrice'] = max_price
            
            # Execute search
            response = self._amadeus_client.shopping.flight_offers_search.get(**search_params)
            
            # Parse and format results
            offers = []
            for offer in response.data:
                parsed_offer = self._parse_flight_offer(offer)
                offers.append(parsed_offer)
            
            return {
                'success': True,
                'origin': origin,
                'destination': destination,
                'departure_date': departure_date,
                'return_date': return_date,
                'offers_count': len(offers),
                'offers': offers,
                'currency': 'USD'
            }
            
        except ResponseError as error:
            self.logger.error(f"Amadeus API error: {error}")
            return {
                'success': False,
                'error': str(error),
                'message': 'Failed to search flights'
            }
        except Exception as e:
            self.logger.error(f"Flight search error: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Unexpected error during flight search'
            }
    
    def _parse_flight_offer(self, offer: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Amadeus flight offer into simplified format."""
        try:
            itineraries = []
            for itinerary in offer.get('itineraries', []):
                segments = []
                for segment in itinerary.get('segments', []):
                    segments.append({
                        'departure': {
                            'airport': segment['departure']['iataCode'],
                            'time': segment['departure']['at']
                        },
                        'arrival': {
                            'airport': segment['arrival']['iataCode'],
                            'time': segment['arrival']['at']
                        },
                        'carrier': segment['carrierCode'],
                        'flight_number': segment['number'],
                        'duration': segment.get('duration', 'N/A')
                    })
                itineraries.append({
                    'segments': segments,
                    'duration': itinerary.get('duration', 'N/A')
                })
            
            price = offer.get('price', {})
            
            return {
                'id': offer.get('id'),
                'price': {
                    'total': float(price.get('total', 0)),
                    'currency': price.get('currency', 'USD')
                },
                'itineraries': itineraries,
                'validating_carrier': offer.get('validatingAirlineCodes', [])[0] if offer.get('validatingAirlineCodes') else 'N/A'
            }
        except Exception as e:
            self.logger.error(f"Error parsing flight offer: {e}")
            return {}
    
    def _get_mock_flight_data(
        self, 
        origin: str, 
        destination: str, 
        departure_date: str, 
        return_date: Optional[str]
    ) -> Dict[str, Any]:
        """Generate mock flight data for demo purposes."""
        return {
            'success': True,
            'mock_data': True,
            'origin': origin.upper(),
            'destination': destination.upper(),
            'departure_date': departure_date,
            'return_date': return_date,
            'offers_count': 3,
            'offers': [
                {
                    'id': 'MOCK001',
                    'price': {'total': 299.99, 'currency': 'USD'},
                    'carrier': 'AA',
                    'departure_time': '08:00',
                    'arrival_time': '16:30',
                    'duration': '8h 30m',
                    'stops': 0
                },
                {
                    'id': 'MOCK002',
                    'price': {'total': 249.99, 'currency': 'USD'},
                    'carrier': 'UA',
                    'departure_time': '14:15',
                    'arrival_time': '23:00',
                    'duration': '8h 45m',
                    'stops': 1
                },
                {
                    'id': 'MOCK003',
                    'price': {'total': 349.99, 'currency': 'USD'},
                    'carrier': 'DL',
                    'departure_time': '06:30',
                    'arrival_time': '15:00',
                    'duration': '8h 30m',
                    'stops': 0
                }
            ],
            'message': 'Using mock data - configure Amadeus API credentials for real results'
        }
    
    async def search_hotels(
        self,
        city_code: str,
        check_in: str,
        check_out: str,
        adults: int = 1,
        max_results: int = 10
    ) -> Dict[str, Any]:
        """
        Search for hotels in a city.
        
        Args:
            city_code: IATA city code (e.g., 'NYC')
            check_in: Check-in date YYYY-MM-DD
            check_out: Check-out date YYYY-MM-DD
            adults: Number of adults
            max_results: Maximum results to return
        
        Returns:
            Dictionary with hotel offers
        """
        # Mock implementation for now
        return {
            'success': True,
            'mock_data': True,
            'city': city_code,
            'check_in': check_in,
            'check_out': check_out,
            'hotels_count': 3,
            'hotels': [
                {
                    'id': 'HOTEL001',
                    'name': f'Grand Hotel {city_code}',
                    'price': {'total': 150.00, 'currency': 'USD', 'per_night': True},
                    'rating': 4.5,
                    'amenities': ['WiFi', 'Pool', 'Gym']
                },
                {
                    'id': 'HOTEL002',
                    'name': f'Budget Inn {city_code}',
                    'price': {'total': 89.00, 'currency': 'USD', 'per_night': True},
                    'rating': 3.8,
                    'amenities': ['WiFi', 'Parking']
                },
                {
                    'id': 'HOTEL003',
                    'name': f'Luxury Suites {city_code}',
                    'price': {'total': 299.00, 'currency': 'USD', 'per_night': True},
                    'rating': 4.9,
                    'amenities': ['WiFi', 'Pool', 'Gym', 'Spa', 'Restaurant']
                }
            ],
            'message': 'Using mock data - hotel API integration coming soon'
        }
    
    async def get_weather_forecast(
        self,
        location: str,
        days: int = 7
    ) -> Dict[str, Any]:
        """
        Get weather forecast for a location.
        
        Args:
            location: City name or coordinates
            days: Number of days to forecast
        
        Returns:
            Weather forecast data
        """
        # Mock implementation
        return {
            'success': True,
            'mock_data': True,
            'location': location,
            'forecast_days': days,
            'forecast': [
                {'date': '2026-02-11', 'temp_high': 72, 'temp_low': 58, 'conditions': 'Sunny'},
                {'date': '2026-02-12', 'temp_high': 70, 'temp_low': 56, 'conditions': 'Partly Cloudy'},
                {'date': '2026-02-13', 'temp_high': 68, 'temp_low': 54, 'conditions': 'Cloudy'},
            ],
            'message': 'Using mock data - weather API integration coming soon'
        }
    
    async def convert_currency(
        self,
        amount: float,
        from_currency: str,
        to_currency: str
    ) -> Dict[str, Any]:
        """
        Convert currency amounts.
        
        Args:
            amount: Amount to convert
            from_currency: Source currency code (e.g., 'USD')
            to_currency: Target currency code (e.g., 'EUR')
        
        Returns:
            Conversion result
        """
        # Mock exchange rates
        mock_rates = {
            ('USD', 'EUR'): 0.92,
            ('EUR', 'USD'): 1.09,
            ('USD', 'GBP'): 0.79,
            ('GBP', 'USD'): 1.27,
        }
        
        rate = mock_rates.get((from_currency, to_currency), 1.0)
        converted = amount * rate
        
        return {
            'success': True,
            'mock_data': True,
            'amount': amount,
            'from_currency': from_currency,
            'to_currency': to_currency,
            'rate': rate,
            'converted_amount': round(converted, 2),
            'message': 'Using mock exchange rates'
        }
