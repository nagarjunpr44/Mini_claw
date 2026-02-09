"""
Research Specialist Agent.

Handles web search, scraping, and information gathering tasks.
"""

from typing import Any

from core.agents.base_specialist import BaseSpecialist
from core.agents.state import AgentState
from core.llm.tool_formatter import format_tool_call_for_execution, format_tools_for_provider
from core.skills.base_skill import SkillContext


class ResearchSpecialist(BaseSpecialist):
    """
    Specialist for web research and information gathering.
    
    Capabilities:
    - Web search (Tavily/Serper)
    - Web scraping (BeautifulSoup)
    - Browser automation (Playwright)
    """
    
    def __init__(self, llm_provider, skill_manager, settings, logger=None):
        super().__init__(
            name="research",
            llm_provider=llm_provider,
            skill_manager=skill_manager,
            allowed_skills=["web_search", "web_scraper", "browser_automation"],
            settings=settings
        )
        if logger:
            self.logger = logger
    
    @property
    def system_prompt(self) -> str:
        return """You are a research specialist AI agent. Your expertise is finding and gathering information.

**Your Capabilities:**
- Search the web for current information
- Scrape web pages for detailed content
- Automate browsers for complex data extraction

**Your Mission:**
- Provide accurate, up-to-date information
- Find multiple sources when possible
- Extract relevant details efficiently

**Important Rules:**
- DO NOT create files, notes, or todos (that's the Writing specialist's job)
- DO NOT execute code or shell commands (that's the Code specialist's job)
- DO NOT process CSV/JSON data (that's the Data specialist's job)
- ONLY focus on information gathering

When you complete your research, return the findings clearly organized."""
    
    @property
    def description(self) -> str:
        return "Expert at web search, scraping, and information gathering. Use for: 'search for', 'find', 'look up', 'what is', 'latest news', 'research'."
    
    async def _execute_task(self, state: AgentState, subtask: str) -> dict[str, Any]:
        """Execute research task using web skills."""
        self.logger.info(f"Research task: {subtask}")
        
        # Get allowed skills
        skills = self._get_allowed_skill_objects()
        if not skills:
            return {
                "success": False,
                "message": "No research skills available",
                "findings": []
            }
        
        # Format tools for LLM
        tool_defs = format_tools_for_provider(skills, self.llm.provider_name)
        
        # Build execution prompt
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"Research Task: {subtask}\n\nUse your tools to gather the requested information."
            }
        ]
        
        try:
            # LLM decides which tools to call
            response = await self.llm.agenerate(
                messages,
                tools=tool_defs,
                temperature=0.2  # Low temperature for consistent tool calling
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
                    self.logger.debug(f"Executing skill: {skill_name}")
                    result = await self.skill_manager.execute_skill(
                        skill_name, params, skill_context
                    )
                    skill_results[skill_name] = result
            
            # Get final response text
            response_text = response.get("content", "") or response.get("text", "")
            
            return {
                "success": True,
                "findings": response_text,
                "skill_results": skill_results,
                "tools_used": list(skill_results.keys())
            }
            
        except Exception as e:
            self.logger.error(f"Research execution failed: {e}", exc_info=True)
            return {
                "success": False,
                "message": f"Research failed: {e}",
                "findings": []
            }
    
    async def _needs_more_specialists(
        self, state: AgentState, result: dict[str, Any]
    ) -> bool:
        """Check if research findings should be saved/processed by other specialists."""
        supervisor_decision = state.get("metadata", {}).get("supervisor_decision", {})
        original_task = supervisor_decision.get("original_task", "").lower()
        
        # Keywords indicating writer needed
        write_keywords = ["note", "save", "remember", "document", "summarize", "write"]
        needs_writer = any(kw in original_task for kw in write_keywords)
        
        # Keywords indicating data processing needed
        data_keywords = ["analyze", "process", "calculate", "statistics"]
        needs_data = any(kw in original_task for kw in data_keywords)
        
        return needs_writer or needs_data
