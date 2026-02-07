"""
Git automation helpers for version control of conversations and memory.

Provides utilities to auto-commit session updates, query commit history,
and restore previous versions of sessions.
"""

import asyncio
import logging
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

from utils.exceptions import GitCommitError

logger = logging.getLogger(__name__)


async def auto_commit(
    message: str,
    files: Optional[list[str]] = None,
    repo_path: Optional[Path] = None,
) -> bool:
    """
    Automatically stage and commit specified files (or all changes).

    Args:
        message: Commit message
        files: List of file paths to commit (relative to repo root). If None, commits all changes.
        repo_path: Path to git repository (defaults to current directory)

    Returns:
        True if commit succeeded, False otherwise

    Raises:
        GitCommitError: If commit fails with an error
    """
    try:
        if repo_path is None:
            repo_path = Path.cwd()

        # Add timestamp to commit message
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        full_message = f"{message} ({timestamp})"

        # Stage files
        if files:
            for file_path in files:
                cmd = ["git", "-C", str(repo_path), "add", file_path]
                result = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                await result.communicate()
        else:
            # Stage all changes
            cmd = ["git", "-C", str(repo_path), "add", "-A"]
            result = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await result.communicate()

        # Check if there are changes to commit
        cmd = ["git", "-C", str(repo_path), "diff", "--staged", "--quiet"]
        result = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        returncode = await result.wait()

        # If returncode is 0, no changes staged
        if returncode == 0:
            logger.debug("No changes to commit")
            return False

        # Commit
        cmd = ["git", "-C", str(repo_path), "commit", "-m", full_message]
        result = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await result.communicate()

        if result.returncode != 0:
            error_msg = stderr.decode() if stderr else "Unknown error"
            logger.error(f"Git commit failed: {error_msg}")
            raise GitCommitError(error_msg)

        logger.info(f"Git commit successful: {full_message}")
        return True

    except Exception as e:
        if isinstance(e, GitCommitError):
            raise
        logger.error(f"Git commit error: {e}", exc_info=True)
        raise GitCommitError(str(e))


async def get_session_commits(
    session_key: str,
    repo_path: Optional[Path] = None,
    limit: int = 20,
) -> list[dict]:
    """
    Get commit history for a specific session.

    Args:
        session_key: Session key to filter commits
        repo_path: Path to git repository
        limit: Maximum number of commits to return

    Returns:
        List of commit dicts with keys: hash, author, date, message
    """
    try:
        if repo_path is None:
            repo_path = Path.cwd()

        # Use git log with grep to filter commits mentioning the session
        cmd = [
            "git",
            "-C",
            str(repo_path),
            "log",
            f"-{limit}",
            "--pretty=format:%H|%an|%ai|%s",
            "--grep",
            session_key,
        ]

        result = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await result.communicate()

        if result.returncode != 0:
            logger.warning(f"Git log failed: {stderr.decode() if stderr else 'Unknown error'}")
            return []

        # Parse output
        commits = []
        for line in stdout.decode().strip().split("\n"):
            if not line:
                continue
            parts = line.split("|", 3)
            if len(parts) == 4:
                commits.append(
                    {
                        "hash": parts[0],
                        "author": parts[1],
                        "date": parts[2],
                        "message": parts[3],
                    }
                )

        return commits

    except Exception as e:
        logger.error(f"Failed to get session commits: {e}", exc_info=True)
        return []


async def checkout_session_version(
    session_key: str,
    commit_hash: str,
    repo_path: Optional[Path] = None,
) -> bool:
    """
    Restore session files to a previous commit.

    Args:
        session_key: Session key
        commit_hash: Git commit hash to restore from
        repo_path: Path to git repository

    Returns:
        True if successful, False otherwise

    Warning:
        This will overwrite current session files!
    """
    try:
        if repo_path is None:
            repo_path = Path.cwd()

        # Construct session directory path
        session_dir = f"data/sessions/{session_key}"

        # Checkout session directory from specific commit
        cmd = [
            "git",
            "-C",
            str(repo_path),
            "checkout",
            commit_hash,
            "--",
            session_dir,
        ]

        result = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await result.communicate()

        if result.returncode != 0:
            error_msg = stderr.decode() if stderr else "Unknown error"
            logger.error(f"Git checkout failed: {error_msg}")
            return False

        logger.info(f"Restored session {session_key} to commit {commit_hash}")
        return True

    except Exception as e:
        logger.error(f"Failed to checkout session version: {e}", exc_info=True)
        return False


def is_git_repo(repo_path: Optional[Path] = None) -> bool:
    """
    Check if the given path is inside a git repository.

    Args:
        repo_path: Path to check (defaults to current directory)

    Returns:
        True if inside a git repo, False otherwise
    """
    try:
        if repo_path is None:
            repo_path = Path.cwd()

        result = subprocess.run(
            ["git", "-C", str(repo_path), "rev-parse", "--git-dir"],
            capture_output=True,
            text=True,
            check=False,
        )
        return result.returncode == 0

    except Exception:
        return False
