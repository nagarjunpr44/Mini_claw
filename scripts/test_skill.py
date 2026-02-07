#!/usr/bin/env python3
"""
Test a specific skill.

Useful for debugging and testing individual skills.
"""

import asyncio
import json
import logging
from pathlib import Path

from config.settings import get_settings
from core.skills.base_skill import SkillContext
from core.skills.skill_manager import SkillManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_skill(skill_name: str, params: dict):
    """
    Test a skill with given parameters.

    Args:
        skill_name: Name of skill to test
        params: Parameters to pass to skill
    """
    settings = get_settings()

    # Initialize skill manager
    skill_manager = SkillManager(
        skills_dir=Path(__file__).parent.parent / "skills",
        default_timeout=settings.agent.skill_execution_timeout,
    )

    # Discover skills
    count = skill_manager.discover_and_register_skills()
    logger.info(f"Loaded {count} skills")

    # Check if skill exists
    if not skill_manager.registry.has(skill_name):
        logger.error(f"Skill not found: {skill_name}")
        logger.info(f"Available skills: {[s.name for s in skill_manager.registry.list_all()]}")
        return

    # Create skill context
    context = SkillContext(
        session_key="test_session",
        user_id="test_user",
        logger=logger,
        settings=settings,
    )

    # Execute skill
    logger.info(f"Executing skill: {skill_name}")
    logger.info(f"Parameters: {json.dumps(params, indent=2)}")

    try:
        result = await skill_manager.execute_skill(skill_name, params, context)

        logger.info("Result:")
        print(json.dumps(result, indent=2))

    except Exception as e:
        logger.error(f"Skill execution failed: {e}", exc_info=True)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Test a skill")
    parser.add_argument("skill_name", help="Name of skill to test")
    parser.add_argument(
        "params",
        nargs="?",
        default="{}",
        help="JSON parameters (default: {})",
    )

    args = parser.parse_args()

    # Parse parameters
    try:
        params = json.loads(args.params)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON parameters: {e}")
        return

    asyncio.run(test_skill(args.skill_name, params))


if __name__ == "__main__":
    main()
