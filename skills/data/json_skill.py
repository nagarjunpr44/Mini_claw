"""
JSON processing skill.

Provides parsing, querying (JQ-like), and validation for JSON data.
"""

import json
import logging
from pathlib import Path
from typing import Any, Optional

import aiofiles
from pydantic import BaseModel, Field

from core.skills.base_skill import BaseSkill, SkillContext

logger = logging.getLogger(__name__)


class JSONInput(BaseModel):
    """Input schema for JSON operations."""

    operation: str = Field(
        ..., description="Operation: 'parse', 'query', 'validate', 'format'"
    )
    source: str = Field(
        ..., description="JSON string or file path (relative to workspace)"
    )
    query: Optional[str] = Field(
        default=None, description="JQ-like query path (e.g., 'data.users[0].name')"
    )


class JSONSkill(BaseSkill):
    """
    Parse and query JSON data.

    Supports parsing, JQ-like querying, validation, and formatting.
    """

    @property
    def name(self) -> str:
        return "json_process"

    @property
    def description(self) -> str:
        return "Parse and query JSON data. Supports JSON strings or files, with JQ-like path queries."

    @property
    def category(self) -> str:
        return "data"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def input_schema(self) -> type[BaseModel]:
        return JSONInput

    def _query_json(self, data: Any, query_path: str) -> Any:
        """
        Query JSON data using a path expression.

        Examples:
            - "users[0]" - First user
            - "data.name" - Nested field
            - "items[*].id" - All IDs in items array
        """
        parts = query_path.split(".")
        current = data

        for part in parts:
            if "[" in part and "]" in part:
                # Array access
                key = part[: part.index("[")]
                index_str = part[part.index("[") + 1 : part.index("]")]

                # Navigate to array
                if key:
                    current = current[key]

                # Handle array index
                if index_str == "*":
                    # Wildcard - return all items
                    if not isinstance(current, list):
                        raise ValueError(f"Cannot use [*] on non-array: {type(current)}")
                    return current
                else:
                    index = int(index_str)
                    current = current[index]
            else:
                # Simple key access
                current = current[part]

        return current

    async def execute(self, params: dict, context: SkillContext) -> dict:
        """Execute JSON operation."""
        operation = params["operation"]
        source = params["source"]
        query = params.get("query")

        try:
            # Determine if source is a file or JSON string
            is_file = False
            json_data = None

            # Try to load as file first
            try:
                file_path = (context.settings.workspace_dir / source).resolve()
                if (
                    file_path.exists()
                    and str(file_path).startswith(str(context.settings.workspace_dir.resolve()))
                ):
                    async with aiofiles.open(file_path, "r") as f:
                        json_str = await f.read()
                    json_data = json.loads(json_str)
                    is_file = True
            except:
                pass

            # If not a file, treat as JSON string
            if json_data is None:
                json_data = json.loads(source)

            if operation == "parse":
                # Parse and return structure info
                def get_structure(obj: Any, max_depth: int = 3, current_depth: int = 0) -> Any:
                    if current_depth >= max_depth:
                        return f"<{type(obj).__name__}>"

                    if isinstance(obj, dict):
                        return {
                            k: get_structure(v, max_depth, current_depth + 1)
                            for k, v in list(obj.items())[:5]
                        }
                    elif isinstance(obj, list):
                        if len(obj) > 0:
                            return [get_structure(obj[0], max_depth, current_depth + 1)]
                        return []
                    else:
                        return f"<{type(obj).__name__}>"

                structure = get_structure(json_data)

                result_data = {
                    "is_file": is_file,
                    "type": type(json_data).__name__,
                    "structure": structure,
                }

                if isinstance(json_data, dict):
                    result_data["keys"] = list(json_data.keys())
                elif isinstance(json_data, list):
                    result_data["length"] = len(json_data)

                logger.info(f"Parsed JSON (is_file={is_file})")

                return {
                    "success": True,
                    "result": result_data,
                }

            elif operation == "query":
                if not query:
                    return {
                        "success": False,
                        "result": None,
                        "error": "query is required for query operation",
                    }

                # Execute query
                try:
                    result = self._query_json(json_data, query)

                    result_data = {
                        "query": query,
                        "result": result,
                        "type": type(result).__name__,
                    }

                    logger.info(f"Queried JSON: {query}")

                    return {
                        "success": True,
                        "result": result_data,
                    }
                except Exception as e:
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Query failed: {e}",
                    }

            elif operation == "validate":
                # Validate JSON (already parsed successfully)
                result_data = {
                    "valid": True,
                    "type": type(json_data).__name__,
                    "size": len(json.dumps(json_data)),
                }

                logger.info("Validated JSON")

                return {
                    "success": True,
                    "result": result_data,
                }

            elif operation == "format":
                # Format JSON with indentation
                formatted = json.dumps(json_data, indent=2, sort_keys=True)

                result_data = {
                    "formatted": formatted,
                    "lines": len(formatted.split("\n")),
                }

                logger.info("Formatted JSON")

                return {
                    "success": True,
                    "result": result_data,
                }

            else:
                return {
                    "success": False,
                    "result": None,
                    "error": f"Unknown operation: {operation}",
                }

        except json.JSONDecodeError as e:
            return {
                "success": False,
                "result": None,
                "error": f"Invalid JSON: {e}",
            }
        except Exception as e:
            logger.error(f"JSON operation failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
