"""
Weather Forecast Skill.

Get weather forecasts for travel destinations.
"""

from typing import Any, Dict

from core.skills.base_skill import BaseSkill, SkillContext
from core.mcp.client import MCPTravelClient


class WeatherForecastSkill(BaseSkill):
    """Get weather forecast for a location."""
    
    _mcp_client: MCPTravelClient = None
    
    @property
    def name(self) -> str:
        return "weather_forecast"
    
    @property
    def description(self) -> str:
        return "Get weather forecast for a travel destination"
    
    @property
    def category(self) -> str:
        return "travel"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """JSON schema for weather forecast parameters."""
        return {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City name or location (e.g., 'New York', 'London')"
                },
                "days": {
                    "type": "integer",
                    "description": "Number of days to forecast (default: 7)",
                    "default": 7
                }
            },
            "required": ["location"]
        }
    
    async def execute(self, params: dict, context: SkillContext) -> Dict[str, Any]:
        """Execute weather forecast."""
        try:
            # Initialize MCP client lazily
            if not WeatherForecastSkill._mcp_client:
                amadeus_key = getattr(context.settings, 'amadeus_api_key', None)
                amadeus_secret = getattr(context.settings, 'amadeus_api_secret', None)
                WeatherForecastSkill._mcp_client = MCPTravelClient(amadeus_key, amadeus_secret)
                await WeatherForecastSkill._mcp_client.initialize()
            
            # Extract parameters
            location = params.get('location')
            days = params.get('days', 7)
            
            if not location:
                return {
                    'success': False,
                    'error': 'Missing required parameter: location'
                }
            
            # Get weather forecast using MCP client
            result = await WeatherForecastSkill._mcp_client.get_weather_forecast(
                location=location,
                days=days
            )
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to get weather forecast'
            }
