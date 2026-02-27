"""
Restaurant Search Skill.

Search for restaurants and dining options using Google Places-like API.
"""

from typing import Any, Dict

from core.skills.base_skill import BaseSkill, SkillContext


class RestaurantSearchSkill(BaseSkill):
    """Search for restaurants and dining options."""
    
    @property
    def name(self) -> str:
        return "restaurant_search"
    
    @property
    def description(self) -> str:
        return "Search for restaurants, cafes, and dining options with filters for cuisine, price, and ratings"
    
    @property
    def category(self) -> str:
        return "travel"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """JSON schema for restaurant search parameters."""
        return {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City or neighborhood name (e.g., 'Manhattan', 'Paris')"
                },
                "latitude": {
                    "type": "number",
                    "description": "Latitude coordinate for search center"
                },
                "longitude": {
                    "type": "number",
                    "description": "Longitude coordinate for search center"
                },
                "cuisine": {
                    "type": "string",
                    "description": "Type of cuisine (e.g., 'Italian', 'Japanese', 'Mexican')"
                },
                "price_level": {
                    "type": "string",
                    "description": "Price range: 'budget', 'moderate', 'expensive', 'luxury'"
                },
                "min_rating": {
                    "type": "number",
                    "description": "Minimum rating (1-5)"
                },
                "open_now": {
                    "type": "boolean",
                    "description": "Only show restaurants currently open",
                    "default": False
                },
                "radius": {
                    "type": "integer",
                    "description": "Search radius in kilometers (default: 5)",
                    "default": 5
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results (default: 15)",
                    "default": 15
                }
            },
            "required": ["location"]
        }
    
    async def execute(self, params: dict, context: SkillContext) -> Dict[str, Any]:
        """Execute restaurant search."""
        try:
            # Extract parameters
            location = params.get('location')
            latitude = params.get('latitude')
            longitude = params.get('longitude')
            cuisine = params.get('cuisine')
            price_level = params.get('price_level')
            min_rating = params.get('min_rating')
            open_now = params.get('open_now', False)
            radius = params.get('radius', 5)
            limit = params.get('limit', 15)
            
            if not location and (latitude is None or longitude is None):
                return {
                    'success': False,
                    'error': 'Must provide either location name or latitude/longitude coordinates'
                }
            
            # For now, return mock data with realistic structure
            # TODO: Integrate with Google Places API or similar service
            mock_restaurants = self._generate_mock_restaurants(
                location=location,
                cuisine=cuisine,
                price_level=price_level,
                min_rating=min_rating,
                limit=limit
            )
            
            return {
                'success': True,
                'data': {
                    'restaurants': mock_restaurants,
                    'total_results': len(mock_restaurants),
                    'location': location,
                    'search_params': {
                        'cuisine': cuisine,
                        'price_level': price_level,
                        'min_rating': min_rating,
                        'radius_km': radius
                    }
                },
                'message': f'Found {len(mock_restaurants)} restaurants in {location}'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to search restaurants'
            }
    
    def _generate_mock_restaurants(self, location: str, cuisine: str = None, 
                                   price_level: str = None, min_rating: float = None,
                                   limit: int = 15) -> list:
        """Generate mock restaurant data for demonstration."""
        cuisines = ['Italian', 'French', 'Japanese', 'Chinese', 'Mexican', 'Indian', 'Thai', 'Mediterranean']
        names = ['Bella Vista', 'Le Gourmet', 'Sakura', 'Dragon Palace', 'Casa Mexicana', 
                'Spice Garden', 'Bangkok Nights', 'Olive Grove']
        
        restaurants = []
        for i in range(min(limit, 8)):
            cuisine_type = cuisine if cuisine else cuisines[i % len(cuisines)]
            base_price = {'budget': 15, 'moderate': 35, 'expensive': 75, 'luxury': 150}
            avg_price = base_price.get(price_level, 35) if price_level else 35
            
            rating = 4.5 if not min_rating else max(min_rating, 4.0)
            
            restaurants.append({
                'name': f"{names[i % len(names)]} - {location}",
                'cuisine': cuisine_type,
                'rating': round(rating + (i * 0.1) % 0.5, 1),
                'price_level': price_level or 'moderate',
                'average_cost_per_person': avg_price + (i * 5),
                'address': f'{100 + i} Main St, {location}',
                'phone': f'+1-555-{1000 + i:04d}',
                'opening_hours': '11:00 AM - 10:00 PM',
                'features': ['Reservations', 'Outdoor Seating', 'Wi-Fi'],
                'description': f'Authentic {cuisine_type} cuisine in the heart of {location}'
            })
        
        return restaurants
