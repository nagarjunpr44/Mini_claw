"""
Code Specialist Agent.

Handles file operations, shell commands, and code execution tasks.
"""

from typing import Any

from core.agents.base_specialist import BaseSpecialist
from core.agents.state import AgentState
from core.llm.tool_formatter import format_tool_call_for_execution, format_tools_for_provider
from core.skills.base_skill import SkillContext


class CodeSpecialist(BaseSpecialist):
    """
    Specialist for file operations and shell command execution.
    
    Capabilities:
    - File operations (read, write, list, sandboxed)
    - Shell command execution (allowlisted commands only)
    """
    
    def __init__(self, llm_provider, skill_manager, settings, logger=None):
        super().__init__(
            name="code",
            llm_provider=llm_provider,
            skill_manager=skill_manager,
            allowed_skills=["file_operations", "shell_execute"],
            settings=settings
        )
        if logger:
            self.logger = logger
    
    @property
    def system_prompt(self) -> str:
        return """You are a code and system operations specialist AI agent.

**Your Capabilities:**
- Read, write, create, and list files (sandboxed to data/ directory)
- Execute safe shell commands (allowlisted only)
- Handle file system operations

**Your Mission:**
- Safely manipulate files and directories
- Execute commands with proper error handling
- Maintain system security

**Important Rules:**
- DO NOT search the web or gather information (that's the Research specialist's job)
- DO NOT create notes or todos (that's the Writing specialist's job)
- DO NOT analyze CSV/JSON data (that's the Data specialist's job)
- ONLY focus on file and system operations
- Always respect sandbox boundaries
- Never execute dangerous commands

When you complete your task, confirm what was done."""
    
    @property
    def description(self) -> str:
        return "Expert at file operations and shell commands. Use for: 'create file', 'read file', 'execute', 'run command', 'list files', 'delete'."
    
    async def _execute_task(self, state: AgentState, subtask: str) -> dict[str, Any]:
        """Execute code/file operation task."""
        self.logger.info(f"Code task: {subtask}")
        
        skills = self._get_allowed_skill_objects()
        if not skills:
            return {
                "success": False,
                "message": "No code skills available",
                "result": None
            }
        
        tool_defs = format_tools_for_provider(skills, self.llm.provider_name)
        
        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": f"Code Task: {subtask}\n\nUse your tools to complete this task safely."
            }
        ]
        
        try:
            response = await self.llm.agenerate(
                messages,
                tools=tool_defs,
                temperature=0.1  # Very low temp for precise operations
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
                "result": response_text,
                "skill_results": skill_results,
                "operations_completed": len(skill_results)
            }
            
        except Exception as e:
            self.logger.error(f"Code execution failed: {e}", exc_info=True)
            return {
                "success": False,
                "message": f"Code operation failed: {e}",
                "result": None
            }
