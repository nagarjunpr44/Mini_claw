"""
Notes management skill.

CRUD operations for markdown notes stored in the workspace.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import aiofiles
from pydantic import BaseModel, Field

from core.skills.base_skill import BaseSkill, SkillContext

logger = logging.getLogger(__name__)


class NotesInput(BaseModel):
    """Input schema for notes operations."""

    operation: str = Field(..., description="Operation: 'create', 'read', 'update', 'delete', 'list'")
    title: Optional[str] = Field(default=None, description="Note title (filename without .md)")
    content: Optional[str] = Field(default=None, description="Note content (for create/update)")


class NotesSkill(BaseSkill):
    """
    Manage markdown notes in the workspace.

    Supports creating, reading, updating, deleting, and listing notes.
    """

    @property
    def name(self) -> str:
        return "notes_manage"

    @property
    def description(self) -> str:
        return "Create, read, update, delete, or list markdown notes. Notes are stored as .md files."

    @property
    def category(self) -> str:
        return "productivity"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def input_schema(self) -> type[BaseModel]:
        return NotesInput

    def _get_notes_dir(self, context: SkillContext) -> Path:
        """Get notes directory, creating if necessary."""
        notes_dir = context.settings.workspace_dir / "notes"
        notes_dir.mkdir(parents=True, exist_ok=True)
        return notes_dir

    def _sanitize_title(self, title: str) -> str:
        """Sanitize note title for use as filename."""
        # Replace unsafe characters
        safe_title = "".join(c if c.isalnum() or c in (" ", "-", "_") else "_" for c in title)
        return safe_title.strip().replace(" ", "_")

    async def execute(self, params: dict, context: SkillContext) -> dict:
        """Execute notes operation."""
        operation = params["operation"]
        title = params.get("title")
        content = params.get("content")

        notes_dir = self._get_notes_dir(context)

        try:
            if operation == "create":
                if not title or not content:
                    return {
                        "success": False,
                        "result": None,
                        "error": "title and content are required for create",
                    }

                safe_title = self._sanitize_title(title)
                note_path = notes_dir / f"{safe_title}.md"

                if note_path.exists():
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Note '{title}' already exists",
                    }

                # Create note with frontmatter
                timestamp = datetime.now().isoformat()
                note_content = f"# {title}\n\n"
                note_content += f"*Created: {timestamp}*\n\n"
                note_content += f"{content}\n"

                async with aiofiles.open(note_path, "w") as f:
                    await f.write(note_content)

                logger.info(f"Created note: {title}")

                return {
                    "success": True,
                    "result": {
                        "title": title,
                        "path": str(note_path),
                        "operation": "create",
                    },
                }

            elif operation == "read":
                if not title:
                    return {
                        "success": False,
                        "result": None,
                        "error": "title is required for read",
                    }

                safe_title = self._sanitize_title(title)
                note_path = notes_dir / f"{safe_title}.md"

                if not note_path.exists():
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Note '{title}' not found",
                    }

                async with aiofiles.open(note_path, "r") as f:
                    note_content = await f.read()

                logger.info(f"Read note: {title}")

                return {
                    "success": True,
                    "result": {
                        "title": title,
                        "content": note_content,
                        "path": str(note_path),
                    },
                }

            elif operation == "update":
                if not title or not content:
                    return {
                        "success": False,
                        "result": None,
                        "error": "title and content are required for update",
                    }

                safe_title = self._sanitize_title(title)
                note_path = notes_dir / f"{safe_title}.md"

                if not note_path.exists():
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Note '{title}' not found",
                    }

                # Update note, preserving header
                timestamp = datetime.now().isoformat()
                note_content = f"# {title}\n\n"
                note_content += f"*Updated: {timestamp}*\n\n"
                note_content += f"{content}\n"

                async with aiofiles.open(note_path, "w") as f:
                    await f.write(note_content)

                logger.info(f"Updated note: {title}")

                return {
                    "success": True,
                    "result": {
                        "title": title,
                        "path": str(note_path),
                        "operation": "update",
                    },
                }

            elif operation == "delete":
                if not title:
                    return {
                        "success": False,
                        "result": None,
                        "error": "title is required for delete",
                    }

                safe_title = self._sanitize_title(title)
                note_path = notes_dir / f"{safe_title}.md"

                if not note_path.exists():
                    return {
                        "success": False,
                        "result": None,
                        "error": f"Note '{title}' not found",
                    }

                note_path.unlink()

                logger.info(f"Deleted note: {title}")

                return {
                    "success": True,
                    "result": {
                        "title": title,
                        "operation": "delete",
                    },
                }

            elif operation == "list":
                # List all notes
                notes = []
                for note_path in sorted(notes_dir.glob("*.md")):
                    stat = note_path.stat()
                    notes.append(
                        {
                            "title": note_path.stem.replace("_", " "),
                            "filename": note_path.name,
                            "size": stat.st_size,
                            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        }
                    )

                logger.info(f"Listed {len(notes)} notes")

                return {
                    "success": True,
                    "result": {
                        "notes": notes,
                        "count": len(notes),
                    },
                }

            else:
                return {
                    "success": False,
                    "result": None,
                    "error": f"Unknown operation: {operation}",
                }

        except Exception as e:
            logger.error(f"Notes operation failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
