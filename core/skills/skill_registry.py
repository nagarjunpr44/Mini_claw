"""
Skill registry for managing all available skills.

Provides a centralized registry for skill discovery and retrieval.
Implemented as a singleton to ensure consistency across the application.
"""

import logging
from typing import Optional

from core.skills.base_skill import BaseSkill
from utils.exceptions import SkillNotFoundError

logger = logging.getLogger(__name__)


class SkillRegistry:
    """
    Singleton registry for all skills.

    Manages skill registration, retrieval, and discovery.
    """

    _instance: Optional["SkillRegistry"] = None
    _skills: dict[str, BaseSkill] = {}

    def __new__(cls):
        """Ensure only one instance exists (singleton pattern)."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._skills = {}
        return cls._instance

    def register(self, skill: BaseSkill) -> None:
        """
        Register a skill.

        Args:
            skill: BaseSkill instance to register

        Raises:
            ValueError: If skill with same name is already registered
        """
        if skill.name in self._skills:
            logger.warning(f"Skill {skill.name} is already registered, overwriting")

        self._skills[skill.name] = skill
        logger.info(f"Registered skill: {skill.name} ({skill.category})")

    def unregister(self, skill_name: str) -> bool:
        """
        Unregister a skill.

        Args:
            skill_name: Name of skill to unregister

        Returns:
            True if skill was unregistered, False if not found
        """
        if skill_name in self._skills:
            del self._skills[skill_name]
            logger.info(f"Unregistered skill: {skill_name}")
            return True
        return False

    def get(self, skill_name: str) -> BaseSkill:
        """
        Get a registered skill by name.

        Args:
            skill_name: Name of the skill

        Returns:
            BaseSkill instance

        Raises:
            SkillNotFoundError: If skill is not registered
        """
        if skill_name not in self._skills:
            raise SkillNotFoundError(skill_name)

        return self._skills[skill_name]

    def has(self, skill_name: str) -> bool:
        """
        Check if a skill is registered.

        Args:
            skill_name: Name of the skill

        Returns:
            True if skill is registered
        """
        return skill_name in self._skills

    def list_all(self) -> list[BaseSkill]:
        """
        Get all registered skills.

        Returns:
            List of BaseSkill instances
        """
        return list(self._skills.values())

    def list_by_category(self, category: str) -> list[BaseSkill]:
        """
        Get skills in a specific category.

        Args:
            category: Category name

        Returns:
            List of BaseSkill instances in the category
        """
        return [skill for skill in self._skills.values() if skill.category == category]

    def get_categories(self) -> list[str]:
        """
        Get all unique skill categories.

        Returns:
            List of category names
        """
        categories = {skill.category for skill in self._skills.values()}
        return sorted(categories)

    def clear(self) -> None:
        """Clear all registered skills (useful for testing)."""
        self._skills.clear()
        logger.warning("Cleared all skills from registry")

    def count(self) -> int:
        """Get number of registered skills."""
        return len(self._skills)

    def __len__(self) -> int:
        """Get number of registered skills."""
        return self.count()

    def __contains__(self, skill_name: str) -> bool:
        """Check if skill is registered (supports 'in' operator)."""
        return self.has(skill_name)

    def __repr__(self) -> str:
        return f"<SkillRegistry: {self.count()} skills>"


# Global registry instance
skill_registry = SkillRegistry()
