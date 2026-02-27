"""
Attraction Search Skill.

Search for tourist attractions and points of interest using Amadeus API.
"""

from typing import Any, Dict

from core.skills.base_skill import BaseSkill, SkillContext
from core.mcp.client import MCPTravelClient


class AttractionSearchSkill(BaseSkill):
    """Search for tourist attractions and points of interest."""
    
    _mcp_client: MCPTravelClient = None
    
    @property
    def name(self) -> str:
        return "attraction_search"
    
    @property
    def description(self) -> str:
        return "Search for tourist attractions, landmarks, and points of interest in a city"
    
    @property
    def category(self) -> str:
        return "travel"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """JSON schema for attraction search parameters."""
        return {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City name or location (e.g., 'Paris', 'New York')"
                },
                "latitude": {
                    "type": "number",
                    "description": "Latitude coordinate for search center (optional if location provided)"
                },
                "longitude": {
                    "type": "number",
                    "description": "Longitude coordinate for search center (optional if location provided)"
                },
                "radius": {
                    "type": "integer",
                    "description": "Search radius in kilometers (default: 10)",
                    "default": 10
                },
                "categories": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by categories (e.g., ['SIGHTS', 'NIGHTLIFE', 'RESTAURANT'])"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results (default: 20)",
                    "default": 20
                }
            },
            "required": []
        }
    
    async def execute(self, params: dict, context: SkillContext) -> Dict[str, Any]:
        """Execute attraction search."""
        try:
            # Initialize MCP client lazily
            if not AttractionSearchSkill._mcp_client:
                amadeus_key = getattr(context.settings, 'amadeus_api_key', None)
                amadeus_secret = getattr(context.settings, 'amadeus_api_secret', None)
                AttractionSearchSkill._mcp_client = MCPTravelClient(amadeus_key, amadeus_secret)
                await AttractionSearchSkill._mcp_client.initialize()
            
            # Extract parameters
            location = params.get('location')
            latitude = params.get('latitude')
            longitude = params.get('longitude')
            radius = params.get('radius', 10)
            categories = params.get('categories', [])
            limit = params.get('limit', 20)
            
            # Need either location or lat/long
            if not location and (latitude is None or longitude is None):
                return {
                    'success': False,
                    'error': 'Must provide either location name or latitude/longitude coordinates'
                }
            
            # Search attractions using MCP client
            result = await AttractionSearchSkill._mcp_client.search_attractions(
                location=location,
                latitude=latitude,
                longitude=longitude,
                radius=radius,
                categories=categories,
                limit=limit
            )
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to search attractions'
            }
