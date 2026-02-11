"""
Flight Search Skill.

Search for flights using Amadeus API through MCP client.
"""

from typing import Any, Dict
from datetime import datetime

from core.skills.base_skill import BaseSkill, SkillContext
from core.mcp.client import MCPTravelClient


class FlightSearchSkill(BaseSkill):
    """Search for flights between cities."""
    
    _mcp_client: MCPTravelClient = None
    
    @property
    def name(self) -> str:
        return "flight_search"
    
    @property
    def description(self) -> str:
        return "Search for flights between cities with date and price filters"
    
    @property
    def category(self) -> str:
        return "travel"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """JSON schema for flight search parameters."""
        return {
            "type": "object",
            "properties": {
                "origin": {
                    "type": "string",
                    "description": "Origin airport IATA code (e.g., 'LAX', 'JFK')"
                },
                "destination": {
                    "type": "string",
                    "description": "Destination airport IATA code (e.g., 'LAX', 'JFK')"
                },
                "departure_date": {
                    "type": "string",
                    "description": "Departure date in YYYY-MM-DD format"
                },
                "return_date": {
                    "type": "string",
                    "description": "Optional return date in YYYY-MM-DD format for round trips"
                },
                "adults": {
                    "type": "integer",
                    "description": "Number of adult passengers (default: 1)",
                    "default": 1
                },
                "max_price": {
                    "type": "integer",
                    "description": "Maximum price in USD (optional)"
                },
                "nonstop_only": {
                    "type": "boolean",
                    "description": "Show only nonstop flights (default: false)",
                    "default": False
                }
            },
            "required": ["origin", "destination", "departure_date"]
        }
    
    async def execute(self, params: dict, context: SkillContext) -> Dict[str, Any]:
        """Execute flight search."""
        try:
            # Initialize MCP client lazily
            if not FlightSearchSkill._mcp_client:
                amadeus_key = getattr(context.settings, 'amadeus_api_key', None)
                amadeus_secret = getattr(context.settings, 'amadeus_api_secret', None)
                FlightSearchSkill._mcp_client = MCPTravelClient(amadeus_key, amadeus_secret)
                await FlightSearchSkill._mcp_client.initialize()
            
            # Extract parameters
            origin = params.get('origin', '').upper()
            destination = params.get('destination', '').upper()
            departure_date = params.get('departure_date')
            return_date = params.get('return_date')
            adults = params.get('adults', 1)
            max_price = params.get('max_price')
            nonstop_only = params.get('nonstop_only', False)
            
            # Validate required parameters
            if not origin or not destination or not departure_date:
                return {
                    'success': False,
                    'error': 'Missing required parameters: origin, destination, departure_date'
                }
            
            # Validate date format
            try:
                datetime.strptime(departure_date, '%Y-%m-%d')
                if return_date:
                    datetime.strptime(return_date, '%Y-%m-%d')
            except ValueError:
                return {
                    'success': False,
                    'error': 'Invalid date format. Use YYYY-MM-DD'
                }
            
            # Search flights using MCP client
            result = await FlightSearchSkill._mcp_client.search_flights(
                origin=origin,
                destination=destination,
                departure_date=departure_date,
                return_date=return_date,
                adults=adults,
                max_price=max_price,
                nonstop_only=nonstop_only
            )
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to search flights'
            }
