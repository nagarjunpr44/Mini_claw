"""
Skill manager for dynamic loading and execution of skills.

Handles:
- Auto-discovery of skills from the skills/ directory
- Skill execution with timeout and error handling
- Execution logging and traces
"""

import asyncio
import importlib
import logging
import time
from pathlib import Path
from typing import Any, Optional

from core.skills.base_skill import BaseSkill, SkillContext
from core.skills.skill_registry import SkillRegistry, skill_registry
from utils.exceptions import SkillExecutionError, SkillNotFoundError, SkillTimeoutError

logger = logging.getLogger(__name__)


class SkillManager:
    """
    Manages skill lifecycle: discovery, loading, and execution.

    Automatically scans the skills/ directory and registers all skills.
    Provides safe execution with timeouts and comprehensive error handling.
    """

    def __init__(
        self,
        skills_dir: Path,
        registry: Optional[SkillRegistry] = None,
        default_timeout: int = 30,
    ):
        """
        Initialize skill manager.

        Args:
            skills_dir: Directory containing skill modules
            registry: Skill registry (defaults to global registry)
            default_timeout: Default execution timeout in seconds
        """
        self.skills_dir = skills_dir
        self.registry = registry or skill_registry
        self.default_timeout = default_timeout

        logger.info(f"Initialized SkillManager with skills_dir={skills_dir}")

    def discover_and_register_skills(self) -> int:
        """
        Discover and register all skills in skills_dir.

        Returns:
            Number of skills registered
        """
        registered_count = 0

        if not self.skills_dir.exists():
            logger.warning(f"Skills directory does not exist: {self.skills_dir}")
            return 0

        # Scan all Python files in skills/ directory and subdirectories
        for skill_file in self.skills_dir.rglob("*_skill.py"):
            try:
                # Convert file path to module path
                relative_path = skill_file.relative_to(self.skills_dir.parent)
                module_path = str(relative_path.with_suffix("")).replace("/", ".")

                # Import module
                module = importlib.import_module(module_path)

                # Find all BaseSkill subclasses in the module
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)

                    # Check if it's a skill class (not the base class)
                    if (
                        isinstance(attr, type)
                        and issubclass(attr, BaseSkill)
                        and attr is not BaseSkill
                    ):
                        # Instantiate and register
                        skill_instance = attr()
                        self.registry.register(skill_instance)
                        registered_count += 1
                        logger.debug(f"Loaded skill: {skill_instance.name}")

            except Exception as e:
                logger.error(f"Failed to load skill from {skill_file}: {e}", exc_info=True)

        logger.info(f"Registered {registered_count} skills")
        return registered_count

    async def execute_skill(
        self,
        skill_name: str,
        params: dict,
        context: SkillContext,
        timeout: Optional[int] = None,
    ) -> dict:
        """
        Execute a skill with timeout and error handling.

        Args:
            skill_name: Name of the skill to execute
            params: Input parameters
            context: Execution context
            timeout: Execution timeout in seconds (uses default if None)

        Returns:
            Dict with keys:
                - success: bool
                - result: Any
                - error: Optional[str]
                - execution_time: float (seconds)
                - skill_name: str
        """
        start_time = time.time()

        try:
            # Get skill from registry
            skill = self.registry.get(skill_name)

            # Execute with timeout
            timeout_seconds = timeout or self.default_timeout

            try:
                result = await asyncio.wait_for(
                    skill.validate_and_execute(params, context), timeout=timeout_seconds
                )
            except asyncio.TimeoutError:
                raise SkillTimeoutError(skill_name, timeout_seconds)

            # Add execution metadata
            execution_time = time.time() - start_time
            result["execution_time"] = execution_time
            result["skill_name"] = skill_name

            logger.info(
                f"Skill {skill_name} executed in {execution_time:.2f}s, "
                f"success={result.get('success', False)}"
            )

            return result

        except SkillNotFoundError as e:
            logger.error(f"Skill not found: {skill_name}")
            return {
                "success": False,
                "result": None,
                "error": str(e),
                "execution_time": time.time() - start_time,
                "skill_name": skill_name,
            }

        except SkillTimeoutError as e:
            logger.error(f"Skill timed out: {skill_name}")
            return {
                "success": False,
                "result": None,
                "error": str(e),
                "execution_time": time.time() - start_time,
                "skill_name": skill_name,
            }

        except Exception as e:
            logger.error(f"Skill execution failed: {skill_name}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": f"Execution failed: {e}",
                "execution_time": time.time() - start_time,
                "skill_name": skill_name,
            }

    async def execute_skills_batch(
        self,
        skill_calls: list[tuple[str, dict]],
        context: SkillContext,
        max_concurrent: int = 5,
    ) -> list[dict]:
        """
        Execute multiple skills concurrently.

        Args:
            skill_calls: List of (skill_name, params) tuples
            context: Execution context
            max_concurrent: Maximum number of concurrent executions

        Returns:
            List of execution result dicts
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def execute_with_semaphore(skill_name: str, params: dict) -> dict:
            async with semaphore:
                return await self.execute_skill(skill_name, params, context)

        tasks = [execute_with_semaphore(name, params) for name, params in skill_calls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error dicts
        formatted_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                skill_name = skill_calls[i][0] if i < len(skill_calls) else "unknown"
                formatted_results.append(
                    {
                        "success": False,
                        "result": None,
                        "error": str(result),
                        "execution_time": 0.0,
                        "skill_name": skill_name,
                    }
                )
            else:
                formatted_results.append(result)

        return formatted_results

    def get_skill_info(self, skill_name: str) -> dict:
        """
        Get information about a skill.

        Args:
            skill_name: Name of the skill

        Returns:
            Dict with skill metadata
        """
        try:
            skill = self.registry.get(skill_name)

            info = {
                "name": skill.name,
                "description": skill.description,
                "category": skill.category,
                "version": skill.version,
            }

            # Add input schema if available
            if skill.input_schema:
                info["input_schema"] = skill.input_schema.model_json_schema()

            return info

        except SkillNotFoundError:
            return {}

    def list_skills(self) -> list[dict]:
        """
        List all available skills with their metadata.

        Returns:
            List of skill info dicts
        """
        skills = self.registry.list_all()
        return [self.get_skill_info(skill.name) for skill in skills]
