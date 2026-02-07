"""
Base skill interface for all MiniClaw skills.

Defines the contract that all skills must implement, including:
- Metadata (name, description, category)
- Input schema validation (Pydantic)
- Async execution with context
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional

from pydantic import BaseModel

logger = logging.getLogger(__name__)


@dataclass
class SkillContext:
    """
    Context provided to skills during execution.

    Contains information about the current session and access to settings.
    """

    session_key: str
    user_id: str
    logger: logging.Logger
    settings: Any  # Settings instance


class BaseSkill(ABC):
    """
    Abstract base class for all skills.

    Skills are the atomic units of work that agents can execute.
    Each skill has a clear purpose, input schema, and execution logic.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Skill name (used for invocation).

        Should be lowercase with underscores (e.g., "web_search").
        """
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """
        Human-readable description of what the skill does.

        Used by LLM to decide when to use this skill.
        """
        pass

    @property
    @abstractmethod
    def category(self) -> str:
        """
        Skill category for organization.

        Examples: "web", "system", "productivity", "data"
        """
        pass

    @property
    @abstractmethod
    def version(self) -> str:
        """Skill version (semantic versioning)."""
        pass

    @property
    def input_schema(self) -> Optional[type[BaseModel]]:
        """
        Pydantic model defining the skill's input parameters.

        If None, skill accepts no parameters.
        """
        return None

    @abstractmethod
    async def execute(self, params: dict, context: SkillContext) -> dict:
        """
        Execute the skill.

        Args:
            params: Input parameters (validated against input_schema if provided)
            context: Execution context with session info and settings

        Returns:
            Dict with keys:
                - success: bool
                - result: Any (skill-specific result)
                - error: Optional[str] (error message if success=False)
        """
        pass

    async def validate_and_execute(
        self, params: dict, context: SkillContext
    ) -> dict:
        """
        Validate parameters and execute skill.

        Args:
            params: Input parameters
           context: Execution context

        Returns:
            Execution result dict
        """
        try:
            # Validate parameters if schema is defined
            if self.input_schema:
                try:
                    validated = self.input_schema(**params)
                    params = validated.model_dump()
                except Exception as e:
                    logger.error(f"Parameter validation failed for {self.name}: {e}")
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Invalid parameters: {e}",
                    }

            # Execute skill
            result = await self.execute(params, context)

            # Ensure result has required keys
            if not isinstance(result, dict):
                return {
                    "success": True,
                    "result": result,
                    "error": None,
                }

            if "success" not in result:
                result["success"] = True
            if "error" not in result:
                result["error"] = None

            return result

        except Exception as e:
            logger.error(f"Skill {self.name} execution failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }

    def __repr__(self) -> str:
        return f"<Skill: {self.name} ({self.category})>"
