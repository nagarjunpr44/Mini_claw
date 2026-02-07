"""
Todo list management skill.

Manages todo items stored as markdown checklist format.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import aiofiles
from pydantic import BaseModel, Field

from core.skills.base_skill import BaseSkill, SkillContext

logger = logging.getLogger(__name__)


class TodosInput(BaseModel):
    """Input schema for todos operations."""

    operation: str = Field(
        ..., description="Operation: 'add', 'list', 'complete', 'delete', 'clear'"
    )
    task: Optional[str] = Field(default=None, description="Task description (for add)")
    task_id: Optional[int] = Field(default=None, description="Task ID (for complete/delete)")


class TodosSkill(BaseSkill):
    """
    Manage a todo list with markdown checklist format.

    Supports adding, listing, completing, and deleting tasks.
    """

    @property
    def name(self) -> str:
        return "todos_manage"

    @property
    def description(self) -> str:
        return "Manage a todo list. Add tasks, mark as complete, delete, or view all tasks."

    @property
    def category(self) -> str:
        return "productivity"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def input_schema(self) -> type[BaseModel]:
        return TodosInput

    def _get_todos_path(self, context: SkillContext) -> Path:
        """Get path to todos file."""
        todos_dir = context.settings.workspace_dir / "todos"
        todos_dir.mkdir(parents=True, exist_ok=True)
        return todos_dir / "todos.md"

    async def _read_todos(self, todos_path: Path) -> list[dict]:
        """Read and parse todos from markdown."""
        if not todos_path.exists():
            return []

        async with aiofiles.open(todos_path, "r") as f:
            content = await f.read()

        todos = []
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("- [ ]") or line.startswith("- [x]"):
                completed = line.startswith("- [x]")
                task = line[6:].strip()
                todos.append({"id": len(todos) + 1, "task": task, "completed": completed})

        return todos

    async def _write_todos(self, todos_path: Path, todos: list[dict]) -> None:
        """Write todos to markdown file."""
        lines = ["# Todo List\n\n"]
        lines.append(f"*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n\n")

        for todo in todos:
            checkbox = "[x]" if todo["completed"] else "[ ]"
            lines.append(f"- {checkbox} {todo['task']}\n")

        async with aiofiles.open(todos_path, "w") as f:
            await f.write("".join(lines))

    async def execute(self, params: dict, context: SkillContext) -> dict:
        """Execute todos operation."""
        operation = params["operation"]
        task = params.get("task")
        task_id = params.get("task_id")

        todos_path = self._get_todos_path(context)

        try:
            if operation == "add":
                if not task:
                    return {
                        "success": False,
                        "result": None,
                        "error": "task is required for add",
                    }

                # Read existing todos
                todos = await self._read_todos(todos_path)

                # Add new task
                todos.append({"id": len(todos) + 1, "task": task, "completed": False})

                # Write back
                await self._write_todos(todos_path, todos)

                logger.info(f"Added todo: {task}")

                return {
                    "success": True,
                    "result": {
                        "task": task,
                        "task_id": len(todos),
                        "operation": "add",
                    },
                }

            elif operation == "list":
                todos = await self._read_todos(todos_path)

                # Separate completed and pending
                pending = [t for t in todos if not t["completed"]]
                completed = [t for t in todos if t["completed"]]

                logger.info(f"Listed {len(todos)} todos")

                return {
                    "success": True,
                    "result": {
                        "todos": todos,
                        "pending": pending,
                        "completed": completed,
                        "total": len(todos),
                        "pending_count": len(pending),
                        "completed_count": len(completed),
                    },
                }

            elif operation == "complete":
                if task_id is None:
                    return {
                        "success": False,
                        "result": None,
                        "error": "task_id is required for complete",
                    }

                todos = await self._read_todos(todos_path)

                # Find and mark as complete
                if task_id < 1 or task_id > len(todos):
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Invalid task_id: {task_id}",
                    }

                todos[task_id - 1]["completed"] = True

                # Write back
                await self._write_todos(todos_path, todos)

                logger.info(f"Completed todo: {task_id}")

                return {
                    "success": True,
                    "result": {
                        "task_id": task_id,
                        "task": todos[task_id - 1]["task"],
                        "operation": "complete",
                    },
                }

            elif operation == "delete":
                if task_id is None:
                    return {
                        "success": False,
                        "result": None,
                        "error": "task_id is required for delete",
                    }

                todos = await self._read_todos(todos_path)

                # Find and delete
                if task_id < 1 or task_id > len(todos):
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Invalid task_id: {task_id}",
                    }

                deleted_task = todos.pop(task_id - 1)

                # Re-number IDs
                for i, todo in enumerate(todos):
                    todo["id"] = i + 1

                # Write back
                await self._write_todos(todos_path, todos)

                logger.info(f"Deleted todo: {task_id}")

                return {
                    "success": True,
                    "result": {
                        "task_id": task_id,
                        "task": deleted_task["task"],
                        "operation": "delete",
                    },
                }

            elif operation == "clear":
                # Clear all completed tasks
                todos = await self._read_todos(todos_path)
                pending = [t for t in todos if not t["completed"]]

                # Re-number IDs
                for i, todo in enumerate(pending):
                    todo["id"] = i + 1

                # Write back
                await self._write_todos(todos_path, pending)

                cleared_count = len(todos) - len(pending)

                logger.info(f"Cleared {cleared_count} completed todos")

                return {
                    "success": True,
                    "result": {
                        "cleared_count": cleared_count,
                        "remaining_count": len(pending),
                        "operation": "clear",
                    },
                }

            else:
                return {
                    "success": False,
                    "result": None,
                    "error": f"Unknown operation: {operation}",
                }

        except Exception as e:
            logger.error(f"Todos operation failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
