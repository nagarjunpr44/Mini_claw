"""
Hotel Search Skill.

Search for hotels in a city with date and amenity filters.
"""

from typing import Any, Dict
from datetime import datetime

from core.skills.base_skill import BaseSkill, SkillContext
from core.mcp.client import MCPTravelClient


class HotelSearchSkill(BaseSkill):
    """Search for hotels in a city."""
    
    _mcp_client: MCPTravelClient = None
    
    @property
    def name(self) -> str:
        return "hotel_search"
    
    @property
    def description(self) -> str:
        return "Search for hotels in a city with check-in/out dates"
    
    @property
    def category(self) -> str:
        return "travel"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """JSON schema for hotel search parameters."""
        return {
            "type": "object",
            "properties": {
                "city_code": {
                    "type": "string",
                    "description": "IATA city code (e.g., 'NYC', 'LON')"
                },
                "check_in": {
                    "type": "string",
                    "description": "Check-in date in YYYY-MM-DD format"
                },
                "check_out": {
                    "type": "string",
                    "description": "Check-out date in YYYY-MM-DD format"
                },
                "adults": {
                    "type": "integer",
                    "description": "Number of adults (default: 1)",
                    "default": 1
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results (default: 10)",
                    "default": 10
                }
            },
            "required": ["city_code", "check_in", "check_out"]
        }
    
    async def execute(self, params: dict, context: SkillContext) -> Dict[str, Any]:
        """Execute hotel search."""
        try:
            # Initialize MCP client lazily
            if not HotelSearchSkill._mcp_client:
                amadeus_key = getattr(context.settings, 'amadeus_api_key', None)
                amadeus_secret = getattr(context.settings, 'amadeus_api_secret', None)
                HotelSearchSkill._mcp_client = MCPTravelClient(amadeus_key, amadeus_secret)
                await HotelSearchSkill._mcp_client.initialize()
            
            # Extract parameters
            city_code = params.get('city_code', '').upper()
            check_in = params.get('check_in')
            check_out = params.get('check_out')
            adults = params.get('adults', 1)
            max_results = params.get('max_results', 10)
            
            # Validate required parameters
            if not city_code or not check_in or not check_out:
                return {
                    'success': False,
                    'error': 'Missing required parameters: city_code, check_in, check_out'
                }
            
            # Validate date format
            try:
                datetime.strptime(check_in, '%Y-%m-%d')
                datetime.strptime(check_out, '%Y-%m-%d')
            except ValueError:
                return {
                    'success': False,
                    'error': 'Invalid date format. Use YYYY-MM-DD'
                }
            
            # Search hotels using MCP client
            result = await HotelSearchSkill._mcp_client.search_hotels(
                city_code=city_code,
                check_in=check_in,
                check_out=check_out,
                adults=adults,
                max_results=max_results
            )
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to search hotels'
            }
