"""
Itinerary Generator Skill.

Generate day-by-day travel itineraries with activities, dining, and transportation.
"""

from typing import Any, Dict, List
from datetime import datetime, timedelta

from core.skills.base_skill import BaseSkill, SkillContext


class ItineraryGeneratorSkill(BaseSkill):
    """Generate comprehensive travel itineraries."""
    
    @property
    def name(self) -> str:
        return "itinerary_generator"
    
    @property
    def description(self) -> str:
        return "Generate day-by-day travel itineraries with activities, timing, and recommendations"
    
    @property
    def category(self) -> str:
        return "travel"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """JSON schema for itinerary generator parameters."""
        return {
            "type": "object",
            "properties": {
                "destination": {
                    "type": "string",
                    "description": "Destination city or location"
                },
                "start_date": {
                    "type": "string",
                    "description": "Trip start date in YYYY-MM-DD format"
                },
                "end_date": {
                    "type": "string",
                    "description": "Trip end date in YYYY-MM-DD format"
                },
                "interests": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Travel interests (e.g., ['culture', 'food', 'adventure', 'relaxation'])"
                },
                "pace": {
                    "type": "string",
                    "description": "Travel pace: 'relaxed', 'moderate', 'packed'",
                    "default": "moderate"
                },
                "budget_per_day": {
                    "type": "number",
                    "description": "Daily budget per person in USD"
                },
                "group_size": {
                    "type": "integer",
                    "description": "Number of travelers (default: 1)",
                    "default": 1
                },
                "special_requirements": {
                    "type": "string",
                    "description": "Special requirements or preferences"
                }
            },
            "required": ["destination", "start_date", "end_date"]
        }
    
    async def execute(self, params: dict, context: SkillContext) -> Dict[str, Any]:
        """Execute itinerary generation."""
        try:
            # Extract parameters
            destination = params.get('destination')
            start_date_str = params.get('start_date')
            end_date_str = params.get('end_date')
            interests = params.get('interests', ['sightseeing', 'culture', 'food'])
            pace = params.get('pace', 'moderate')
            budget_per_day = params.get('budget_per_day', 150)
            group_size = params.get('group_size', 1)
            special_requirements = params.get('special_requirements', '')
            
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
            
            # Calculate number of days
            num_days = (end_date - start_date).days + 1
            
            if num_days < 1:
                return {
                    'success': False,
                    'error': 'End date must be after start date'
                }
            
            # Generate itinerary
            itinerary = self._generate_itinerary(
                destination=destination,
                start_date=start_date,
                num_days=num_days,
                interests=interests,
                pace=pace,
                budget_per_day=budget_per_day
            )
            
            return {
                'success': True,
                'data': {
                    'itinerary': itinerary,
                    'destination': destination,
                    'duration_days': num_days,
                    'total_budget_estimate': budget_per_day * num_days * group_size,
                    'group_size': group_size,
                    'travel_pace': pace,
                    'interests': interests
                },
                'message': f'Generated {num_days}-day itinerary for {destination}'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to generate itinerary'
            }
    
    def _generate_itinerary(self, destination: str, start_date: datetime,
                           num_days: int, interests: List[str], pace: str,
                           budget_per_day: float) -> List[Dict[str, Any]]:
        """Generate day-by-day itinerary."""
        activities_per_day = {'relaxed': 3, 'moderate': 5, 'packed': 7}
        num_activities = activities_per_day.get(pace, 5)
        
        # Sample activities database (in production, this would come from APIs)
        activity_templates = {
            'culture': [
                {'name': 'Visit Local Museum', 'duration': 2, 'cost': 25, 'time': '09:00'},
                {'name': 'Historical Walking Tour', 'duration': 3, 'cost': 40, 'time': '10:00'},
                {'name': 'Art Gallery Visit', 'duration': 2, 'cost': 20, 'time': '14:00'}
            ],
            'food': [
                {'name': 'Local Market Food Tour', 'duration': 2, 'cost': 60, 'time': '10:00'},
                {'name': 'Cooking Class', 'duration': 3, 'cost': 85, 'time': '15:00'},
                {'name': 'Fine Dining Experience', 'duration': 2, 'cost': 100, 'time': '19:00'}
            ],
            'adventure': [
                {'name': 'Hiking Trail', 'duration': 4, 'cost': 15, 'time': '08:00'},
                {'name': 'Water Sports Activity', 'duration': 3, 'cost': 75, 'time': '10:00'},
                {'name': 'Zip-lining Adventure', 'duration': 2, 'cost': 90, 'time': '14:00'}
            ],
            'sightseeing': [
                {'name': 'Iconic Landmark Visit', 'duration': 2, 'cost': 30, 'time': '09:00'},
                {'name': 'Scenic City Tour', 'duration': 3, 'cost': 50, 'time': '10:00'},
                {'name': 'Sunset Viewpoint', 'duration': 1, 'cost': 0, 'time': '18:00'}
            ],
            'relaxation': [
                {'name': 'Spa Treatment', 'duration': 2, 'cost': 120, 'time': '14:00'},
                {'name': 'Beach Time', 'duration': 3, 'cost': 0, 'time': '11:00'},
                {'name': 'Yoga Session', 'duration': 1, 'cost': 25, 'time': '07:00'}
            ]
        }
        
        itinerary = []
        
        for day_num in range(num_days):
            current_date = start_date + timedelta(days=day_num)
            day_activities = []
            
            # Select activities based on interests
            for interest in interests[:3]:  # Limit to top 3 interests
                templates = activity_templates.get(interest, activity_templates['sightseeing'])
                activity = templates[day_num % len(templates)].copy()
                activity['category'] = interest
                activity['location'] = destination
                day_activities.append(activity)
            
            # Add meals
            day_activities.extend([
                {
                    'name': 'Breakfast',
                    'type': 'meal',
                    'time': '08:00',
                    'duration': 1,
                    'cost': budget_per_day * 0.15,
                    'location': 'Hotel/Local Cafe'
                },
                {
                    'name': 'Lunch',
                    'type': 'meal',
                    'time': '13:00',
                    'duration': 1,
                    'cost': budget_per_day * 0.20,
                    'location': 'Local Restaurant'
                },
                {
                    'name': 'Dinner',
                    'type': 'meal',
                    'time': '19:00',
                    'duration': 1.5,
                    'cost': budget_per_day * 0.25,
                    'location': 'Restaurant'
                }
            ])
            
            # Sort by time
            day_activities.sort(key=lambda x: x.get('time', '00:00'))
            
            itinerary.append({
                'day': day_num + 1,
                'date': current_date.strftime('%Y-%m-%d'),
                'day_of_week': current_date.strftime('%A'),
                'activities': day_activities,
                'estimated_cost': sum(a.get('cost', 0) for a in day_activities),
                'notes': f'Day {day_num + 1} in {destination}'
            })
        
        return itinerary
