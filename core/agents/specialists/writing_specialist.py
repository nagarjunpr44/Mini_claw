"""
Writing Specialist Agent.

Handles note-taking, todo management, and writing tasks.
"""

from typing import Any

from core.agents.base_specialist import BaseSpecialist
from core.agents.state import AgentState
from core.llm.tool_formatter import format_tool_call_for_execution, format_tools_for_provider
from core.skills.base_skill import SkillContext


class WritingSpecialist(BaseSpecialist):
    """
    Specialist for writing, notes, and task management.
    
    Capabilities:
    - Create and manage markdown notes
    - Manage todo lists
    - Organize information
    """
    
    def __init__(self, llm_provider, skill_manager, settings, logger=None):
        super().__init__(
            name="writing",
            llm_provider=llm_provider,
            skill_manager=skill_manager,
            allowed_skills=["notes_manage", "todos_manage"],
            settings=settings
        )
        if logger:
            self.logger = logger
    
    @property
    def system_prompt(self) -> str:
        return """You are a writing and organization specialist AI agent.

**Your Capabilities:**
- Create, read, update, and delete notes (markdown format)
- Manage todo lists and tasks
- Organize and summarize information

**Your Mission:**
- Help users organize their thoughts and information
- Create clear, well-structured notes
- Maintain actionable todo lists

**Important Rules:**
- DO NOT search the web or gather information (that's the Research specialist's job)
- DO NOT execute code or file operations (that's the Code specialist's job)
- DO NOT analyze data (that's the Data specialist's job)
- ONLY focus on writing, notes, and todos

When you create notes or todos, confirm what was created."""
    
    @property
    def description(self) -> str:
        return "Expert at note-taking, todos, and writing. Use for: 'create note', 'add todo', 'write', 'summarize', 'organize', 'remember this'."
    
    async def _execute_task(self, state: AgentState, subtask: str) -> dict[str, Any]:
        """Execute writing/organization task."""
        self.logger.info(f"Writing task: {subtask}")
        
        skills = self._get_allowed_skill_objects()
        if not skills:
            return {
                "success": False,
                "message": "No writing skills available",
                "content": ""
            }
        
        tool_defs = format_tools_for_provider(skills, self.llm.provider_name)
        
        # Check if we have research findings to incorporate
        specialist_outputs = state.get("metadata", {}).get("specialist_outputs", [])
        research_findings = ""
        for output in specialist_outputs:
            if output.get("specialist") == "researcher":
                research_findings = output.get("result", {}).get("findings", "")
                break
        
        context = f"\nPrevious Research Findings:\n{research_findings}" if research_findings else ""
        
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"Writing Task: {subtask}{context}\n\nCreate appropriate notes or todos."
            }
        ]
        
        try:
            response = await self.llm.agenerate(
                messages,
                tools=tool_defs,
                temperature=0.7  # Higher temp for creative writing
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
                "content": response_text,
                "skill_results": skill_results,
                "items_created": len(skill_results)
            }
            
        except Exception as e:
            self.logger.error(f"Writing execution failed: {e}", exc_info=True)
            return {
                "success": False,
                "message": f"Writing failed: {e}",
                "content": ""
            }
