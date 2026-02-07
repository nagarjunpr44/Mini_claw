"""
File operations skill with sandboxing.

Provides safe read/write operations on files within the workspace directory.
"""

import logging
from pathlib import Path
from typing import Optional

import aiofiles
from pydantic import BaseModel, Field

from core.skills.base_skill import BaseSkill, SkillContext

logger = logging.getLogger(__name__)


class FileOpsInput(BaseModel):
    """Input schema for file operations."""

    operation: str = Field(
        ..., description="Operation: 'read', 'write', 'append', 'list', 'delete'"
    )
    path: str = Field(..., description="File path (relative to workspace)")
    content: Optional[str] = Field(default=None, description="Content to write (for write/append)")


class FileOpsSkill(BaseSkill):
    """
    Perform file operations (read, write, append, list, delete).

    All operations are sandboxed to the workspace directory for security.
    """

    @property
    def name(self) -> str:
        return "file_operations"

    @property
    def description(self) -> str:
        return "Read, write, append, list, or delete files in the workspace. All paths are relative to the workspace directory."

    @property
    def category(self) -> str:
        return "system"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def input_schema(self) -> type[BaseModel]:
        return FileOpsInput

    def _sandbox_path(self, path: str, workspace_dir: Path) -> Path:
        """
        Ensure path is within workspace directory (sandbox).

        Args:
            path: User-provided path
            workspace_dir: Workspace directory

        Returns:
            Absolute path within workspace

        Raises:
            ValueError: If path tries to escape workspace
        """
        full_path = (workspace_dir / path).resolve()

        # Check if path is within workspace
        if not str(full_path).startswith(str(workspace_dir.resolve())):
            raise ValueError(f"Path '{path}' is outside workspace directory")

        return full_path

    async def execute(self, params: dict, context: SkillContext) -> dict:
        """Execute file operation."""
        operation = params["operation"]
        path = params["path"]
        content = params.get("content")

        workspace_dir = context.settings.workspace_dir

        try:
            # Sandbox path
            full_path = self._sandbox_path(path, workspace_dir)

            if operation == "read":
                if not full_path.exists():
                    return {
                        "success": False,
                        "result": None,
                        "error": f"File not found: {path}",
                    }

                async with aiofiles.open(full_path, "r") as f:
                    file_content = await f.read()

                logger.info(f"Read file: {path} ({len(file_content)} chars)")

                return {
                    "success": True,
                    "result": {
                        "path": path,
                        "content": file_content,
                        "size": len(file_content),
                    },
                }

            elif operation == "write":
                if content is None:
                    return {
                        "success": False,
                        "result": None,
                        "error": "content is required for write operation",
                    }

                # Create parent directories
                full_path.parent.mkdir(parents=True, exist_ok=True)

                async with aiofiles.open(full_path, "w") as f:
                    await f.write(content)

                logger.info(f"Wrote file: {path} ({len(content)} chars)")

                return {
                    "success": True,
                    "result": {
                        "path": path,
                        "size": len(content),
                        "operation": "write",
                    },
                }

            elif operation == "append":
                if content is None:
                    return {
                        "success": False,
                        "result": None,
                        "error": "content is required for append operation",
                    }

                # Create parent directories
                full_path.parent.mkdir(parents=True, exist_ok=True)

                async with aiofiles.open(full_path, "a") as f:
                    await f.write(content)

                logger.info(f"Appended to file: {path} ({len(content)} chars)")

                return {
                    "success": True,
                    "result": {
                        "path": path,
                        "appended": len(content),
                        "operation": "append",
                    },
                }

            elif operation == "list":
                if not full_path.exists():
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Directory not found: {path}",
                    }

                if not full_path.is_dir():
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Not a directory: {path}",
                    }

                # List directory contents
                items = []
                for item in full_path.iterdir():
                    items.append(
                        {
                            "name": item.name,
                            "type": "directory" if item.is_dir() else "file",
                            "size": item.stat().st_size if item.is_file() else None,
                        }
                    )

                logger.info(f"Listed directory: {path} ({len(items)} items)")

                return {
                    "success": True,
                    "result": {
                        "path": path,
                        "items": items,
                    },
                }

            elif operation == "delete":
                if not full_path.exists():
                    return {
                        "success": False,
                        "result": None,
                        "error": f"File not found: {path}",
                    }

                if full_path.is_dir():
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Cannot delete directory (use with caution): {path}",
                    }

                full_path.unlink()

                logger.info(f"Deleted file: {path}")

                return {
                    "success": True,
                    "result": {
                        "path": path,
                        "operation": "delete",
                    },
                }

            else:
                return {
                    "success": False,
                    "result": None,
                    "error": f"Unknown operation: {operation}",
                }

        except ValueError as e:
            # Sandbox violation
            logger.warning(f"Sandbox violation attempt: {e}")
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
        except Exception as e:
            logger.error(f"File operation failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
