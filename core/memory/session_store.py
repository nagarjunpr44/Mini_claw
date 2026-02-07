"""
Markdown-based session storage (OpenClaw pattern).

Stores conversations as human-readable markdown files with:
- Daily logs (YYYY-MM-DD.md)
- Curated long-term memory (memory.md)
- JSON metadata (metadata.json)
- Optional JSONL traces for debugging
"""

import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import aiofiles

from utils.exceptions import MemoryError, SessionNotFoundError

logger = logging.getLogger(__name__)


@dataclass
class SessionMetadata:
    """Session metadata stored in metadata.json."""

    session_key: str
    user_id: str
    channel: str
    created_at: str  # ISO format timestamp
    last_active: str  # ISO format timestamp
    tags: list[str]
    message_count: int = 0


@dataclass
class Message:
    """Individual message in a conversation."""

    role: str  # "user" or "assistant"
    content: str
    timestamp: str  # ISO format timestamp
    metadata: Optional[dict] = None


class SessionStore:
    """
    File-based session storage using markdown for conversations.

    Directory structure per session:
        data/sessions/{session_key}/
            ├── metadata.json       # Session info
            ├── memory.md          # Curated long-term facts
            ├── 2026-02-07.md     # Daily conversation log
            ├── 2026-02-08.md     # Next day's log
            └── .traces/           # Optional JSONL traces
    """

    def __init__(self, sessions_dir: Path):
        """
        Initialize session store.

        Args:
            sessions_dir: Base directory for all sessions
        """
        self.sessions_dir = sessions_dir
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

    def _get_session_dir(self, session_key: str) -> Path:
        """Get directory path for a session."""
        return self.sessions_dir / session_key

    def _get_metadata_path(self, session_key: str) -> Path:
        """Get path to metadata.json."""
        return self._get_session_dir(session_key) / "metadata.json"

    def _get_memory_path(self, session_key: str) -> Path:
        """Get path to memory.md."""
        return self._get_session_dir(session_key) / "memory.md"

    def _get_daily_log_path(self, session_key: str, date: Optional[str] = None) -> Path:
        """Get path to daily markdown log (defaults to today)."""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        return self._get_session_dir(session_key) / f"{date}.md"

    async def create_session(
        self, session_key: str, user_id: str, channel: str, tags: Optional[list[str]] = None
    ) -> SessionMetadata:
        """
        Create a new session.

        Args:
            session_key: Unique session identifier
            user_id: User identifier
            channel: Channel name (telegram, discord, http)
            tags: Optional list of tags

        Returns:
            SessionMetadata instance
        """
        session_dir = self._get_session_dir(session_key)
        session_dir.mkdir(parents=True, exist_ok=True)

        # Create metadata
        now = datetime.now().isoformat()
        metadata = SessionMetadata(
            session_key=session_key,
            user_id=user_id,
            channel=channel,
            created_at=now,
            last_active=now,
            tags=tags or [],
        )

        # Write metadata.json
        metadata_path = self._get_metadata_path(session_key)
        async with aiofiles.open(metadata_path, "w") as f:
            await f.write(json.dumps(asdict(metadata), indent=2))

        # Initialize memory.md with template
        memory_path = self._get_memory_path(session_key)
        async with aiofiles.open(memory_path, "w") as f:
            await f.write("# Long-term Memory\n\n")
            await f.write("<!-- Agent maintains curated facts about the user here -->\n\n")

        logger.info(f"Created session: {session_key}")
        return metadata

    async def session_exists(self, session_key: str) -> bool:
        """Check if a session exists."""
        return self._get_metadata_path(session_key).exists()

    async def get_metadata(self, session_key: str) -> SessionMetadata:
        """
        Load session metadata.

        Args:
            session_key: Session identifier

        Returns:
            SessionMetadata instance

        Raises:
            SessionNotFoundError: If session doesn't exist
        """
        metadata_path = self._get_metadata_path(session_key)
        if not metadata_path.exists():
            raise SessionNotFoundError(session_key)

        try:
            async with aiofiles.open(metadata_path, "r") as f:
                data = json.loads(await f.read())
            return SessionMetadata(**data)
        except Exception as e:
            raise MemoryError("load_metadata", str(e))

    async def update_metadata(self, metadata: SessionMetadata) -> None:
        """Update session metadata."""
        metadata_path = self._get_metadata_path(metadata.session_key)
        async with aiofiles.open(metadata_path, "w") as f:
            await f.write(json.dumps(asdict(metadata), indent=2))

    async def append_message(
        self,
        session_key: str,
        role: str,
        content: str,
        metadata: Optional[dict] = None,
    ) -> None:
        """
        Append a message to today's conversation log.

        Args:
            session_key: Session identifier
            role: Message role ("user" or "assistant")
            content: Message content
            metadata: Optional metadata dict
        """
        # Get today's log file
        log_path = self._get_daily_log_path(session_key)

        # Create session if it doesn't exist
        if not await self.session_exists(session_key):
            raise SessionNotFoundError(session_key)

        # Add header if this is a new day file
        if not log_path.exists():
            async with aiofiles.open(log_path, "w") as f:
                date = datetime.now().strftime("%Y-%m-%d")
                await f.write(f"# {date}\n\n")

        # Append message in markdown format
        timestamp = datetime.now().strftime("%H:%M")
        role_display = role.capitalize()

        async with aiofiles.open(log_path, "a") as f:
            await f.write(f"## {timestamp} - {role_display}\n")
            await f.write(f"{content}\n\n")

        # Update metadata
        session_metadata = await self.get_metadata(session_key)
        session_metadata.last_active = datetime.now().isoformat()
        session_metadata.message_count += 1
        await self.update_metadata(session_metadata)

        logger.debug(f"Appended message to session {session_key}")

    async def get_messages(
        self,
        session_key: str,
        limit: int = 10,
        since_date: Optional[str] = None,
    ) -> list[Message]:
        """
        Retrieve recent messages from markdown logs.

        Args:
            session_key: Session identifier
            limit: Maximum number of messages to return
            since_date: Optional date string (YYYY-MM-DD) to start from

        Returns:
            List of Message objects (most recent first)
        """
        session_dir = self._get_session_dir(session_key)
        if not session_dir.exists():
            return []

        # Find all daily log files
        log_files = sorted(session_dir.glob("????-??-??.md"), reverse=True)

        messages = []
        for log_file in log_files:
            # Parse messages from markdown
            async with aiofiles.open(log_file, "r") as f:
                content = await f.read()

            # Simple markdown parsing
            lines = content.split("\n")
            current_message = None

            for line in lines:
                # Match message headers like "## 14:32 - User"
                if line.startswith("## ") and " - " in line:
                    # Save previous message
                    if current_message:
                        messages.append(current_message)
                        if len(messages) >= limit:
                            return messages

                    # Parse new message header
                    parts = line[3:].split(" - ", 1)
                    if len(parts) == 2:
                        time_str = parts[0].strip()
                        role = parts[1].strip().lower()
                        date_str = log_file.stem
                        timestamp = f"{date_str}T{time_str}:00"

                        current_message = Message(
                            role=role, content="", timestamp=timestamp, metadata=None
                        )
                elif current_message and line.strip():
                    # Add to current message content
                    if current_message.content:
                        current_message.content += "\n"
                    current_message.content += line

            # Save last message
            if current_message:
                messages.append(current_message)

            if len(messages) >= limit:
                break

        return messages[:limit]

    async def update_memory(self, session_key: str, facts: list[str]) -> None:
        """
        Update long-term memory facts.

        Args:
            session_key: Session identifier
            facts: List of new facts to add
        """
        memory_path = self._get_memory_path(session_key)

        # Read existing content
        if memory_path.exists():
            async with aiofiles.open(memory_path, "r") as f:
                existing = await f.read()
        else:
            existing = "# Long-term Memory\n\n"

        # Append new facts
        async with aiofiles.open(memory_path, "a") as f:
            for fact in facts:
                await f.write(f"- {fact}\n")

        logger.info(f"Updated memory for session {session_key} with {len(facts)} facts")

    async def get_memory_facts(self, session_key: str) -> list[str]:
        """
        Get curated long-term memory facts.

        Args:
            session_key: Session identifier

        Returns:
            List of fact strings
        """
        memory_path = self._get_memory_path(session_key)
        if not memory_path.exists():
            return []

        async with aiofiles.open(memory_path, "r") as f:
            content = await f.read()

        # Parse markdown list items
        facts = []
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("- "):
                facts.append(line[2:])

        return facts

    async def list_sessions(self, user_id: Optional[str] = None) -> list[SessionMetadata]:
        """
        List all sessions, optionally filtered by user.

        Args:
            user_id: Optional user ID to filter by

        Returns:
            List of SessionMetadata
        """
        sessions = []

        for session_dir in self.sessions_dir.iterdir():
            if not session_dir.is_dir():
                continue

            metadata_path = session_dir / "metadata.json"
            if not metadata_path.exists():
                continue

            try:
                async with aiofiles.open(metadata_path, "r") as f:
                    data = json.loads(await f.read())
                metadata = SessionMetadata(**data)

                if user_id is None or metadata.user_id == user_id:
                    sessions.append(metadata)
            except Exception as e:
                logger.warning(f"Failed to load metadata for {session_dir.name}: {e}")

        return sorted(sessions, key=lambda s: s.last_active, reverse=True)
