"""
Shell command execution skill with allowlist.

Provides safe execution of allowed shell commands within the workspace.
"""

import asyncio
import logging
from typing import Optional

from pydantic import BaseModel, Field

from core.skills.base_skill import BaseSkill, SkillContext

logger = logging.getLogger(__name__)


class ShellInput(BaseModel):
    """Input schema for shell command execution."""

    command: str = Field(..., description="Shell command to execute")
    cwd: Optional[str] = Field(
        default=None, description="Working directory (relative to workspace)"
    )


class ShellSkill(BaseSkill):
    """
    Execute allowed shell commands safely.

    Only whitelisted commands are permitted for security.
    Commands run in the workspace directory by default.
    """

    # Allowlist of safe commands
    ALLOWED_COMMANDS = {
        "ls",
        "cat",
        "pwd",
        "grep",
        "find",
        "wc",
        "head",
        "tail",
        "echo",
        "date",
        "which",
    }

    @property
    def name(self) -> str:
        return "shell_execute"

    @property
    def description(self) -> str:
        return f"Execute shell commands safely. Allowed commands: {', '.join(sorted(self.ALLOWED_COMMANDS))}"

    @property
    def category(self) -> str:
        return "system"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def input_schema(self) -> type[BaseModel]:
        return ShellInput

    def _is_command_allowed(self, command: str) -> bool:
        """Check if command is in allowlist."""
        # Extract base command (first word)
        base_command = command.strip().split()[0] if command.strip() else ""

        # Remove any path components
        base_command = base_command.split("/")[-1]

        return base_command in self.ALLOWED_COMMANDS

    async def execute(self, params: dict, context: SkillContext) -> dict:
        """Execute shell command."""
        command = params["command"]
        cwd = params.get("cwd")

        # Check if command is allowed
        if not self._is_command_allowed(command):
            base_cmd = command.strip().split()[0] if command.strip() else ""
            return {
                "success": False,
                "result": None,
                "error": f"Command '{base_cmd}' is not allowed. Allowed: {', '.join(sorted(self.ALLOWED_COMMANDS))}",
            }

        # Determine working directory
        if cwd:
            work_dir = context.settings.workspace_dir / cwd
            if not work_dir.exists():
                return {
                    "success": False,
                    "result": None,
                    "error": f"Directory not found: {cwd}",
                }
        else:
            work_dir = context.settings.workspace_dir

        try:
            # Execute command
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(work_dir),
            )

            # Wait for completion with timeout
            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10.0)
            except asyncio.TimeoutError:
                process.kill()
                return {
                    "success": False,
                    "result": None,
                    "error": "Command timed out after 10 seconds",
                }

            stdout_text = stdout.decode("utf-8", errors="ignore") if stdout else ""
            stderr_text = stderr.decode("utf-8", errors="ignore") if stderr else ""

            success = process.returncode == 0

            logger.info(f"Shell command executed: {command} (exit code: {process.returncode})")

            return {
                "success": success,
                "result": {
                    "command": command,
                    "stdout": stdout_text,
                    "stderr": stderr_text,
                    "exit_code": process.returncode,
                    "cwd": str(work_dir),
                },
                "error": stderr_text if not success else None,
            }

        except Exception as e:
            logger.error(f"Shell command failed: {e}", exc_info=True)
            return {
                "success": False,
                "result": None,
                "error": str(e),
            }
