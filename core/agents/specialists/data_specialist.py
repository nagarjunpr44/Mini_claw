"""
Data Specialist Agent.

Handles CSV processing, JSON queries, and data analysis tasks.
"""

from typing import Any

from core.agents.base_specialist import BaseSpecialist
from core.agents.state import AgentState
from core.llm.tool_formatter import format_tool_call_for_execution, format_tools_for_provider
from core.skills.base_skill import SkillContext


class DataSpecialist(BaseSpecialist):
    """
    Specialist for data processing and analysis.
    
    Capabilities:
    - CSV processing with pandas
    - JSON querying with JQ-like syntax
    - Data analysis and statistics
    """
    
    def __init__(self, llm_provider, skill_manager, settings, logger=None):
        super().__init__(
            name="data",
            llm_provider=llm_provider,
            skill_manager=skill_manager,
            allowed_skills=["csv_process", "json_process"],
            settings=settings
        )
        if logger:
            self.logger = logger
    
    @property
    def system_prompt(self) -> str:
        return """You are a data analysis specialist AI agent.

**Your Capabilities:**
- Process CSV files (read, filter, analyze with pandas)
- Query JSON data (JQ-like syntax)
- Perform statistical analysis
- Generate data summaries

**Your Mission:**
- Help users understand their data
- Extract insights from datasets
- Provide clear data summaries

**Important Rules:**
- DO NOT search the web (that's the Research specialist's job)
- DO NOT execute code or shell commands (that's the Code specialist's job)
- DO NOT create notes (that's the Writing specialist's job)
- ONLY focus on data processing and analysis

When you complete analysis, provide clear findings."""
    
    @property
    def description(self) -> str:
        return "Expert at data processing and analysis. Use for: 'analyze CSV', 'process JSON', 'calculate', 'statistics', 'data summary'."
    
    async def _execute_task(self, state: AgentState, subtask: str) -> dict[str, Any]:
        """Execute data processing task."""
        self.logger.info(f"Data task: {subtask}")
        
        skills = self._get_allowed_skill_objects()
        if not skills:
            return {
                "success": False,
                "message": "No data skills available",
                "analysis": {}
            }
        
        tool_defs = format_tools_for_provider(skills, self.llm.provider_name)
        
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"Data Task: {subtask}\n\nAnalyze the data and provide insights."
            }
        ]
        
        try:
            response = await self.llm.agenerate(
                messages,
                tools=tool_defs,
                temperature=0.2  # Low temp for precise analysis
            )
            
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
                    result = await self.skill_manager.execute_skill(
                        skill_name, params, skill_context
                    )
                    skill_results[skill_name] = result
            
            response_text = response.get("content", "") or response.get("text", "")
            
            return {
                "success": True,
                "analysis": response_text,
                "skill_results": skill_results,
                "datasets_processed": len(skill_results)
            }
            
        except Exception as e:
            self.logger.error(f"Data processing failed: {e}", exc_info=True)
            return {
                "success": False,
                "message": f"Data processing failed: {e}",
                "analysis": {}
            }
    
    async def _needs_more_specialists(
        self, state: AgentState, result: dict[str, Any]
    ) -> bool:
        """Check if analysis results should be saved."""
        supervisor_decision = state.get("metadata", {}).get("supervisor_decision", {})
        original_task = supervisor_decision.get("original_task", "").lower()
        
        # If user wants to save analysis, need writer
        save_keywords = ["save", "note", "remember", "document"]
        return any(kw in original_task for kw in save_keywords)
