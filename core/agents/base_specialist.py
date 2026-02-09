"""
Base class for specialist agents in hierarchical multi-agent system.

Defines the interface that all specialist agents must implement.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any

from core.agents.state import AgentState
from core.llm.provider import LLMProvider
from core.skills.skill_manager import SkillManager

logger = logging.getLogger(__name__)


class BaseSpecialist(ABC):
    """
    Abstract base class for specialist agents.
    
    Each specialist focuses on a specific domain (research, coding, writing, etc.)
    and has access only to relevant skills for that domain.
    """
    
    def __init__(
        self,
        name: str,
        llm_provider: LLMProvider,
        skill_manager: SkillManager,
        allowed_skills: list[str],
        settings: Any,
    ):
        """
        Initialize specialist agent.
        
        Args:
            name: Specialist name (e.g., "researcher", "coder")
            llm_provider: LLM provider for generation
            skill_manager: Global skill manager
            allowed_skills: List of skill names this specialist can use
            settings: Application settings
        """
        self.name = name
        self.llm = llm_provider
        self.skill_manager = skill_manager
        self.allowed_skills = allowed_skills
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.{name}")
    
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """
        System prompt defining the specialist's role and capabilities.
        
        Should clearly describe:
        - What this specialist is expert at
        - What tools/skills it has access to
        - What it should NOT try to do
        """
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """
        Brief description for supervisor to decide when to use this specialist.
        
        Used by supervisor agent for routing decisions.
        """
        pass
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        Execute specialist's task.
        
        Args:
            state: Current agent state with supervisor's task assignment
        
        Returns:
            Updated state with specialist's output
        """
        self.logger.info(f"{self.name} specialist executing task")
        
        try:
            # Get task from supervisor decision
            supervisor_decision = state.get("metadata", {}).get("supervisor_decision", {})
            subtask = supervisor_decision.get("subtask", "")
            
            if not subtask:
                self.logger.warning(f"{self.name} received empty subtask")
                return self._mark_complete(state, "No task provided", success=False)
            
            # Execute the specialist's work
            result = await self._execute_task(state, subtask)
            
            # Record output
            self._record_output(state, result)
            
            # Determine if more work needed
            needs_more_work = await self._needs_more_specialists(state, result)
            state["metadata"]["needs_more_work"] = needs_more_work
            
            self.logger.info(
                f"{self.name} completed task. Needs more work: {needs_more_work}"
            )
            
            return state
            
        except Exception as e:
            self.logger.error(f"{self.name} failed: {e}", exc_info=True)
            return self._mark_complete(state, f"Error: {e}", success=False)
    
    @abstractmethod
    async def _execute_task(self, state: AgentState, subtask: str) -> dict[str, Any]:
        """
        Execute the specialist's core task logic.
        
        Args:
            state: Current agent state
            subtask: Specific task assigned by supervisor
        
        Returns:
            Dict with execution results
        """
        pass
    
    async def _needs_more_specialists(
        self, state: AgentState, result: dict[str, Any]
    ) -> bool:
        """
        Determine if other specialists are needed after this work.
        
        Override in subclass for specialist-specific logic.
        
        Args:
            state: Current state
            result: This specialist's output
        
        Returns:
            True if supervisor should route to another specialist
        """
        return False  # Default: no more work needed
    
    def _record_output(self, state: AgentState, result: dict[str, Any]) -> None:
        """Record specialist output in state metadata."""
        if "specialist_outputs" not in state["metadata"]:
            state["metadata"]["specialist_outputs"] = []
        
        state["metadata"]["specialist_outputs"].append({
            "specialist": self.name,
            "task": state["metadata"]["supervisor_decision"].get("subtask", ""),
            "result": result,
            "success": result.get("success", True)
        })
    
    def _mark_complete(self, state: AgentState, message: str, success: bool = True) -> AgentState:
        """Mark task as complete with message."""
        state["metadata"]["needs_more_work"] = False
        self._record_output(state, {
            "success": success,
            "message": message
        })
        return state
    
    def _get_allowed_skill_objects(self) -> list[Any]:
        """Get skill objects for allowed skills."""
        skills = []
        for skill_name in self.allowed_skills:
            if self.skill_manager.registry.has(skill_name):
                skills.append(self.skill_manager.registry.get(skill_name))
        return skills
