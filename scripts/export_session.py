#!/usr/bin/env python3
"""
Export a session to various formats.

Supports exporting to JSON, Markdown, or plain text.
"""

import argparse
import asyncio
import json
import logging
from pathlib import Path

from config.settings import get_settings
from core.memory.session_store import SessionStore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def export_session(session_key: str, output_file: Path, format: str):
    """
    Export a session to file.

    Args:
        session_key: Session identifier
        output_file: Output file path
        format: Export format (json, markdown, text)
    """
    settings = get_settings()
    session_store = SessionStore(settings.sessions_dir)

    # Check if session exists
    if not await session_store.session_exists(session_key):
        logger.error(f"Session not found: {session_key}")
        return

    # Load session data
    metadata = await session_store.load_metadata(session_key)
    messages = await session_store.load_messages(session_key)
    memory_facts = await session_store.load_memory(session_key)

    logger.info(f"Exporting session: {session_key}")
    logger.info(f"  Messages: {len(messages)}")
    logger.info(f"  Memory facts: {len(memory_facts)}")

    # Export based on format
    if format == "json":
        export_json(metadata, messages, memory_facts, output_file)
    elif format == "markdown":
        export_markdown(metadata, messages, memory_facts, output_file)
    elif format == "text":
        export_text(metadata, messages, memory_facts, output_file)
    else:
        logger.error(f"Unknown format: {format}")
        return

    logger.info(f"Exported to: {output_file}")


def export_json(metadata, messages, memory_facts, output_file: Path):
    """Export to JSON format."""
    data = {
        "session_key": metadata.session_key,
        "user_id": metadata.user_id,
        "channel": metadata.channel,
        "created_at": metadata.created_at.isoformat(),
        "updated_at": metadata.updated_at.isoformat(),
        "messages": [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp.isoformat(),
                "metadata": msg.metadata,
            }
            for msg in messages
        ],
        "memory_facts": memory_facts,
    }

    output_file.write_text(json.dumps(data, indent=2))


def export_markdown(metadata, messages, memory_facts, output_file: Path):
    """Export to Markdown format."""
    lines = [
        f"# Session: {metadata.session_key}",
        "",
        f"**User ID:** {metadata.user_id}",
        f"**Channel:** {metadata.channel}",
        f"**Created:** {metadata.created_at.isoformat()}",
        f"**Updated:** {metadata.updated_at.isoformat()}",
        "",
        "## Conversation",
        "",
    ]

    for msg in messages:
        role_display = "**User:**" if msg.role == "user" else "**Assistant:**"
        lines.append(f"{role_display} {msg.content}")
        lines.append("")

    if memory_facts:
        lines.extend(["## Memory Facts", ""])
        for fact in memory_facts:
            lines.append(f"- {fact}")

    output_file.write_text("\n".join(lines))


def export_text(metadata, messages, memory_facts, output_file: Path):
    """Export to plain text format."""
    lines = [
        f"Session: {metadata.session_key}",
        f"User ID: {metadata.user_id}",
        f"Channel: {metadata.channel}",
        f"Created: {metadata.created_at.isoformat()}",
        f"Updated: {metadata.updated_at.isoformat()}",
        "",
        "=" * 60,
        "CONVERSATION",
        "=" * 60,
        "",
    ]

    for msg in messages:
        role_display = "User" if msg.role == "user" else "Assistant"
        lines.append(f"[{role_display}]")
        lines.append(msg.content)
        lines.append("")

    if memory_facts:
        lines.extend([
            "=" * 60,
            "MEMORY FACTS",
            "=" * 60,
            "",
        ])
        for fact in memory_facts:
            lines.append(f"- {fact}")

    output_file.write_text("\n".join(lines))


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Export a session")
    parser.add_argument("session_key", help="Session identifier")
    parser.add_argument("output_file", type=Path, help="Output file path")
    parser.add_argument(
        "--format",
        choices=["json", "markdown", "text"],
        default="markdown",
        help="Export format (default: markdown)",
    )

    args = parser.parse_args()

    asyncio.run(export_session(args.session_key, args.output_file, args.format))


if __name__ == "__main__":
    main()
