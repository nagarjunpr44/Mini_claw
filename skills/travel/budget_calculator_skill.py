"""
Budget Calculator Skill.

Calculate comprehensive trip budgets with cost breakdowns and recommendations.
"""

from typing import Any, Dict
from datetime import datetime

from core.skills.base_skill import BaseSkill, SkillContext


class BudgetCalculatorSkill(BaseSkill):
    """Calculate trip budgets with detailed cost breakdown."""
    
    @property
    def name(self) -> str:
        return "budget_calculator"
    
    @property
    def description(self) -> str:
        return "Calculate trip budgets with accommodation, flights, food, activities, and transportation costs"
    
    @property
    def category(self) -> str:
        return "travel"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """JSON schema for budget calculator parameters."""
        return {
            "type": "object",
            "properties": {
                "destination": {
                    "type": "string",
                    "description": "Destination city or country"
                },
                "origin": {
                    "type": "string",
                    "description": "Origin city for flight calculations"
                },
                "start_date": {
                    "type": "string",
                    "description": "Trip start date in YYYY-MM-DD format"
                },
                "end_date": {
                    "type": "string",
                    "description": "Trip end date in YYYY-MM-DD format"
                },
                "travelers": {
                    "type": "integer",
                    "description": "Number of travelers (default: 1)",
                    "default": 1
                },
                "accommodation_type": {
                    "type": "string",
                    "description": "Type of accommodation: 'budget', 'mid-range', 'luxury'",
                    "default": "mid-range"
                },
                "activity_level": {
                    "type": "string",
                    "description": "Activity level: 'low', 'medium', 'high'",
                    "default": "medium"
                },
                "include_flights": {
                    "type": "boolean",
                    "description": "Include flight costs in budget",
                    "default": True
                },
                "currency": {
                    "type": "string",
                    "description": "Preferred currency code (default: 'USD')",
                    "default": "USD"
                }
            },
            "required": ["destination", "start_date", "end_date"]
        }
    
    async def execute(self, params: dict, context: SkillContext) -> Dict[str, Any]:
        """Execute budget calculation."""
        try:
            # Extract parameters
            destination = params.get('destination')
            origin = params.get('origin', 'New York')
            start_date_str = params.get('start_date')
            end_date_str = params.get('end_date')
            travelers = params.get('travelers', 1)
            accommodation_type = params.get('accommodation_type', 'mid-range')
            activity_level = params.get('activity_level', 'medium')
            include_flights = params.get('include_flights', True)
            currency = params.get('currency', 'USD')
            
            # Validate required parameters
            if not all([destination, start_date_str, end_date_str]):
                return {
                    'success': False,
                    'error': 'Missing required parameters: destination, start_date, end_date'
                }
            
            # Parse dates
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
            except ValueError:
                return {
                    'success': False,
                    'error': 'Invalid date format. Use YYYY-MM-DD'
                }
            
            # Calculate number of days and nights
            num_days = (end_date - start_date).days
            num_nights = max(num_days, 1)
            
            if num_days < 0:
                return {
                    'success': False,
                    'error': 'End date must be after start date'
                }
            
            # Calculate budget breakdown
            budget_breakdown = self._calculate_budget(
                destination=destination,
                origin=origin,
                num_days=num_days + 1,  # Including arrival day
                num_nights=num_nights,
                travelers=travelers,
                accommodation_type=accommodation_type,
                activity_level=activity_level,
                include_flights=include_flights
            )
            
            return {
                'success': True,
                'data': {
                    'budget_breakdown': budget_breakdown,
                    'destination': destination,
                    'origin': origin,
                    'duration': {
                        'days': num_days + 1,
                        'nights': num_nights
                    },
                    'travelers': travelers,
                    'currency': currency,
                    'accommodation_type': accommodation_type,
                    'activity_level': activity_level
                },
                'message': f'Budget calculated for {num_days + 1}-day trip to {destination}'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to calculate budget'
            }
    
    def _calculate_budget(self, destination: str, origin: str, num_days: int,
                         num_nights: int, travelers: int, accommodation_type: str,
                         activity_level: str, include_flights: bool) -> Dict[str, Any]:
        """Calculate detailed budget breakdown."""
        
        # Base costs per night (hotel per room)
        accommodation_costs = {
            'budget': 60,
            'mid-range': 120,
            'luxury': 300
        }
        hotel_per_night = accommodation_costs.get(accommodation_type, 120)
        
        # Daily food costs per person
        food_costs = {
            'budget': 30,
            'mid-range': 60,
            'luxury': 120
        }
        food_per_day = food_costs.get(accommodation_type, 60)
        
        # Activity costs per day per person
        activity_costs = {
            'low': 20,
            'medium': 50,
            'high': 100
        }
        activities_per_day = activity_costs.get(activity_level, 50)
        
        # Local transportation per day per person
        local_transport_per_day = 15
        
        # Calculate flight costs (mock estimation based on distance)
        flight_cost_per_person = 500 if include_flights else 0
        
        # Calculate totals
        accommodation_total = hotel_per_night * num_nights
        food_total = food_per_day * num_days * travelers
        activities_total = activities_per_day * num_days * travelers
        local_transport_total = local_transport_per_day * num_days * travelers
        flights_total = flight_cost_per_person * travelers if include_flights else 0
        
        # Miscellaneous (10% of other costs)
        subtotal = accommodation_total + food_total + activities_total + local_transport_total
        miscellaneous = subtotal * 0.10
        
        # Grand total
        grand_total = subtotal + flights_total + miscellaneous
        
        # Per person costs
        per_person_total = grand_total / travelers if travelers > 0 else grand_total
        
        return {
            'breakdown': {
                'accommodation': {
                    'total': round(accommodation_total, 2),
                    'per_night': hotel_per_night,
                    'nights': num_nights,
                    'type': accommodation_type
                },
                'food': {
                    'total': round(food_total, 2),
                    'per_person_per_day': food_per_day,
                    'days': num_days
                },
                'activities': {
                    'total': round(activities_total, 2),
                    'per_person_per_day': activities_per_day,
                    'level': activity_level
                },
                'local_transportation': {
                    'total': round(local_transport_total, 2),
                    'per_person_per_day': local_transport_per_day
                },
                'flights': {
                    'total': round(flights_total, 2),
                    'per_person': flight_cost_per_person,
                    'included': include_flights
                },
                'miscellaneous': {
                    'total': round(miscellaneous, 2),
                    'description': 'Tips, souvenirs, emergencies (10% buffer)'
                }
            },
            'summary': {
                'grand_total': round(grand_total, 2),
                'per_person': round(per_person_total, 2),
                'per_day_per_person': round(per_person_total / num_days, 2) if num_days > 0 else 0,
                'travelers': travelers,
                'days': num_days
            },
            'recommendations': [
                f"Budget accommodation in {destination} averages ${hotel_per_night}/night",
                f"Expect to spend around ${food_per_day}/day on meals",
                f"Set aside ${activities_per_day}/day for activities and attractions",
                "Consider travel insurance (not included in this estimate)",
                "Book flights and accommodation in advance for better rates"
            ]
        }
