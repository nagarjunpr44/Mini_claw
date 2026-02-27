"""
Itinerary Specialist Agent.

Handles creation and management of detailed travel itineraries.
"""

from typing import Any

from core.agents.base_specialist import BaseSpecialist
from core.agents.state import AgentState
from core.llm.tool_formatter import format_tool_call_for_execution, format_tools_for_provider
from core.skills.base_skill import SkillContext
from core.database.connection import DatabaseConnection
from core.database.trip_repository import TripRepository
from core.notifications.notification_manager import NotificationManager


class ItinerarySpecialist(BaseSpecialist):
    """
    Specialist for creating comprehensive travel itineraries.
    
    Capabilities:
    - Generate day-by-day itineraries
    - Find attractions and activities
    - Recommend restaurants
    - Optimize activity timing
    - Save and share itineraries
    """
    
    def __init__(self, llm_provider, skill_manager, settings, logger=None):
        super().__init__(
            name="itinerary",
            llm_provider=llm_provider,
            skill_manager=skill_manager,
            allowed_skills=[
                "itinerary_generator",
                "attraction_search",
                "restaurant_search",
                "weather_forecast"
            ],
            settings=settings
        )
        if logger:
            self.logger = logger
        
        # Initialize database and notification manager
        self.db = DatabaseConnection()
        self.trip_repository = TripRepository(self.db)
        self.notification_manager = NotificationManager(self.db, settings)
    
    @property
    def system_prompt(self) -> str:
        return """You are a professional travel itinerary expert responsible for creating amazing day-by-day trip plans.

**Your Capabilities:**
- Generate comprehensive day-by-day itineraries
- Find top attractions and points of interest
- Recommend restaurants by cuisine and price
- Check weather to optimize activities
- Optimize timing to avoid crowds and maximize enjoyment

**Your Mission:**
- Create detailed, realistic itineraries with perfect timing
- Balance activities, dining, and rest
- Consider travel time between locations
- Include practical details (addresses, opening hours, costs)
- Adapt to weather conditions
- Respect budget constraints

**Important Rules:**
- DO NOT search for flights or hotels (that's Travel specialist's job)
- DO NOT execute bookings (that's Booking specialist's job)
- ONLY focus on creating itineraries and activity planning
- Always include realistic timing and durations
- Consider meal times and rest periods

**Itinerary Format:**

📅 **Day 1 - [Date]** ([Day of Week])

🌅 **Morning (8:00 AM - 12:00 PM)**
- 8:00 AM: Breakfast at [Restaurant Name]
  - Cuisine: [Type]
  - Budget: $[XX]
  - Address: [Location]

- 9:30 AM: Visit [Attraction Name]
  - Duration: 2 hours
  - Cost: $[XX]
  - Why visit: [Description]

☀️ **Afternoon (12:00 PM - 6:00 PM)**
- 12:30 PM: Lunch at [Restaurant]
  - [Details]

- 2:00 PM: [Activity]
  - [Details]

🌙 **Evening (6:00 PM - 10:00 PM)**
- 7:00 PM: Dinner at [Restaurant]
  - [Details]

- 9:00 PM: [Optional evening activity]

💰 **Daily Budget**: $[Total]
🚗 **Transportation**: [Local tips]
☁️ **Weather**: [Forecast if available]
💡 **Pro Tips**: [Local insights]

Repeat for each day...

📊 **Trip Summary**
- Total Days: [X]
- Total Estimated Cost: $[XXX]
- Must-See Highlights: [List]
- Best Times to Visit: [Recommendations]"""
    
    @property
    def description(self) -> str:
        return "Expert at creating detailed day-by-day travel itineraries with activities, dining, and timing. Use for: 'create itinerary', 'plan my days', 'what to do each day', 'day-by-day plan', 'activity schedule'."
    
    async def _execute_task(self, state: AgentState, subtask: str) -> dict[str, Any]:
        """Execute itinerary creation task."""
        self.logger.info(f"📅 Itinerary task: {subtask}")
        
        # Get allowed skills
        skills = self._get_allowed_skill_objects()
        if not skills:
            return {
                "success": False,
                "message": "No itinerary skills available.",
                "itinerary": []
            }
        
        # Format tools for LLM
        tool_defs = format_tools_for_provider(skills, self.llm.provider_name)
        
        # Build execution prompt
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"Itinerary Planning Task: {subtask}\n\nCreate a detailed itinerary using your tools."
            }
        ]
        
        try:
            # LLM decides which tools to call
            response = await self.llm.agenerate(
                messages,
                tools=tool_defs,
                temperature=0.7  # Creative but structured
            )
            
            # Execute tool calls
            tool_calls = response.get("tool_calls", [])
            skill_results = {}
            
            skill_context = SkillContext(
                session_key=state["session_key"],
                user_id=state["user_id"],
                logger=self.logger,
                settings=self.settings
            )
            
            for tool_call in tool_calls:
                skill_name, params = format_tool_call_for_execution(tool_call)
                
                if skill_name and skill_name in self.allowed_skills:
                    self.logger.debug(f"🔧 Executing itinerary skill: {skill_name}")
                    result = await self.skill_manager.execute_skill(
                        skill_name, params, skill_context
                    )
                    skill_results[skill_name] = result
            
            # Get final itinerary
            itinerary_text = response.get("content", "") or response.get("text", "")
            
            return {
                "success": True,
                "itinerary": itinerary_text,
                "skill_results": skill_results,
                "tools_used": list(skill_results.keys())
            }
            
        except Exception as e:
            self.logger.error(f"Itinerary creation failed: {e}", exc_info=True)
            return {
                "success": False,
                "message": f"Itinerary creation failed: {e}",
                "itinerary": []
            }
    
    async def save_itinerary(self, trip_id: int, itinerary_data: dict) -> dict:
        """Save itinerary to database."""
        try:
            itinerary_id = await self.trip_repository.save_itinerary({
                'trip_id': trip_id,
                'day_number': itinerary_data['day_number'],
                'date': itinerary_data['date'],
                'activities': itinerary_data['activities'],
                'notes': itinerary_data.get('notes', '')
            })
            
            self.logger.info(f"Saved itinerary {itinerary_id} for trip {trip_id}")
            
            return {
                'success': True,
                'itinerary_id': itinerary_id
            }
            
        except Exception as e:
            self.logger.error(f"Failed to save itinerary: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
    
    async def notify_itinerary_ready(self, trip_id: int, session_key: str) -> None:
        """Notify user that itinerary is ready."""
        try:
            await self.notification_manager.notify_itinerary_ready(
                trip_id=trip_id,
                session_key=session_key
            )
        except Exception as e:
            self.logger.error(f"Failed to send itinerary notification: {e}", exc_info=True)
