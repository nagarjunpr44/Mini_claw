"""
Tool formatter for converting skill definitions to LLM-compatible tool schemas.

Handles differences between OpenAI and Anthropic tool calling formats.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)


def format_tools_for_provider(skills: list[Any], provider: str) -> list[dict]:
    """
    Convert skills to LLM tool format.

    Args:
        skills: List of BaseSkill instances
        provider: Provider name ("openai" or "anthropic")

    Returns:
        List of tool definition dicts
    """
    tools = []

    for skill in skills:
        tool_def = {
            "name": skill.name,
            "description": skill.description,
        }

        # Get input schema from skill
        if hasattr(skill, "input_schema") and skill.input_schema:
            # Pydantic model to JSON schema
            try:
                schema = skill.input_schema.model_json_schema()

                if provider == "openai":
                    tool_def["parameters"] = schema
                elif provider == "anthropic":
                    # Anthropic uses same format
                    tool_def["input_schema"] = schema
                else:
                    # Default to OpenAI format
                    tool_def["parameters"] = schema

            except Exception as e:
                logger.warning(f"Failed to generate schema for {skill.name}: {e}")
                # Fallback to basic schema
                tool_def["parameters"] = {
                    "type": "object",
                    "properties": {},
                }

        tools.append(tool_def)

    logger.debug(f"Formatted {len(tools)} tools for {provider}")
    return tools


def format_tool_call_for_execution(tool_call: dict) -> tuple[str, dict]:
    """
    Extract skill name and parameters from LLM tool call.

    Args:
        tool_call: Tool call dict from LLM response

    Returns:
        Tuple of (skill_name, parameters)
    """
    # Handle different tool call formats
    if isinstance(tool_call, dict):
        name = tool_call.get("name") or tool_call.get("function", {}).get("name")
        
        # Extract arguments
        args = tool_call.get("args") or tool_call.get("arguments") or {}
        
        # Parse arguments if they're a string
        if isinstance(args, str):
            import json
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse arguments: {args}")
                args = {}

        return name, args

    # Fallback
    logger.warning(f"Unknown tool call format: {tool_call}")
    return "", {}
