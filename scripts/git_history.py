#!/usr/bin/env python3
"""
View git history for sessions.

Shows all git commits related to a specific session.
"""

import argparse
import asyncio
import logging

from utils.git_helper import get_session_commits

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def show_git_history(session_key: str):
    """
    Show git history for a session.

    Args:
        session_key: Session identifier
    """
    logger.info(f"Loading git history for session: {session_key}")

    commits = await get_session_commits(session_key)

    if not commits:
        print(f"No commits found for session: {session_key}")
        return

    print(f"\n{'=' * 80}")
    print(f"Git History for Session: {session_key}")
    print(f"{'=' * 80}\n")

    for commit in commits:
        print(f"Commit:  {commit['hash']}")
        print(f"Author:  {commit['author']}")
        print(f"Date:    {commit['date']}")
        print(f"Message: {commit['message']}")
        print(f"{'-' * 80}\n")

    print(f"Total commits: {len(commits)}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="View git history for a session")
    parser.add_argument("session_key", help="Session identifier")

    args = parser.parse_args()

    asyncio.run(show_git_history(args.session_key))


if __name__ == "__main__":
    main()
