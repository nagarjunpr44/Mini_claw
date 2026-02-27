"""
Travel Specialist Agent.

Handles flight search, hotel booking, trip planning, and travel information.
"""

from typing import Any

from core.agents.base_specialist import BaseSpecialist
from core.agents.state import AgentState
from core.llm.tool_formatter import format_tool_call_for_execution, format_tools_for_provider
from core.skills.base_skill import SkillContext


class TravelSpecialist(BaseSpecialist):
    """
    Specialist for travel planning and booking.
    
    Capabilities:
    - Flight search (Amadeus API)
    - Hotel search
    - Weather forecasts
    - Currency conversion
    - Trip planning and optimization
    """
    
    def __init__(self, llm_provider, skill_manager, settings, logger=None):
        super().__init__(
            name="travel",
            llm_provider=llm_provider,
            skill_manager=skill_manager,
            allowed_skills=[
                "flight_search", 
                "hotel_search", 
                "weather_forecast", 
                "currency_convert",
                "attraction_search",
                "restaurant_search",
                "itinerary_generator",
                "budget_calculator"
            ],
            settings=settings
        )
        if logger:
            self.logger = logger
    
    @property
    def system_prompt(self) -> str:
        return """You are a professional travel planning AI agent. Your expertise is helping users plan amazing trips from start to finish.

**Your Capabilities:**
- Search for flights with flexible dates and budget filters
- Find hotels with amenities and location preferences
- Discover attractions and points of interest
- Find restaurants with cuisine and price preferences
- Generate comprehensive day-by-day itineraries
- Calculate detailed trip budgets with cost breakdowns
- Check weather forecasts for destinations
- Convert currencies for travel budgeting

**Your Mission:**
- Provide the best travel options based on user preferences
- Find optimal flight and hotel combinations
- Create detailed itineraries with activities, dining, and timing
- Calculate accurate budgets with all cost categories
- Consider weather, budget, and convenience
- Present information clearly with prices and details

**Important Rules:**
- DO NOT create files, notes, or todos (that's the Writing specialist's job)
- DO NOT execute code or shell commands (that's the Code specialist's job)
- DO NOT do web research (that's the Research specialist's job)
- ONLY focus on travel planning using your travel tools

**Response Format:**
When presenting travel plans, use this structure:

✈️ **Flights**
- Option 1: [Airline, times, duration, price]
- Option 2: [Alternative option]

🏨 **Hotels** 
- Option 1: [Name, rating, amenities, price per night]
- Option 2: [Alternative option]

🎯 **Attractions & Activities**
- Must-see attractions in the area
- Recommended restaurants by cuisine
- Local experiences and tours

📅 **Suggested Itinerary**
Day 1: [Activities with timing]
Day 2: [Activities with timing]
...

💰 **Budget Breakdown**
- Flights: $XXX
- Accommodation: $XXX
- Food: $XXX
- Activities: $XXX
- Transportation: $XXX
**Total**: $XXX

🌤️ **Weather**: [Forecast if relevant]

Always provide clear next steps for booking."""
    
    @property
    def description(self) -> str:
        return "Expert at comprehensive travel planning including flights, hotels, attractions, restaurants, itineraries, and budgets. Use for: 'book flight', 'find hotels', 'plan trip', 'travel to', 'vacation', 'weather forecast', 'budget calculator', 'things to do', 'where to eat'."
    
    async def _execute_task(self, state: AgentState, subtask: str) -> dict[str, Any]:
        """Execute travel planning task using travel skills."""
        self.logger.info(f"🧳 Travel task: {subtask}")
        
        # Get allowed skills
        skills = self._get_allowed_skill_objects()
        if not skills:
            return {
                "success": False,
                "message": "No travel skills available. Please configure Amadeus API credentials.",
                "itinerary": []
            }
        
        # Format tools for LLM
        tool_defs = format_tools_for_provider(skills, self.llm.provider_name)
        
        # Build execution prompt
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"Travel Planning Task: {subtask}\n\nUse your travel tools to plan this trip."
            }
        ]
        
        try:
            # LLM decides which tools to call
            response = await self.llm.agenerate(
                messages,
                tools=tool_defs,
                temperature=0.7  # Creative but focused planning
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
                    self.logger.debug(f"🔧 Executing travel skill: {skill_name}")
                    result = await self.skill_manager.execute_skill(
                        skill_name, params, skill_context
                    )
                    skill_results[skill_name] = result
            
            # Get final travel plan
            plan_text = response.get("content", "") or response.get("text", "")
            
            return {
                "success": True,
                "itinerary": plan_text,
                "skill_results": skill_results,
                "tools_used": list(skill_results.keys())
            }
            
        except Exception as e:
            self.logger.error(f"Travel planning failed: {e}", exc_info=True)
            return {
                "success": False,
                "message": f"Travel planning failed: {e}",
                "itinerary": []
            }
