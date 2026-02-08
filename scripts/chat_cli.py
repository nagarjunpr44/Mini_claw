#!/usr/bin/env python3
"""
Simple CLI chat interface.

Interactive command-line chat for testing the agent.
"""

import asyncio
import logging
import sys

from config.logging_config import setup_logging
from config.settings import get_settings
from core.orchestrator.simple_orchestrator import SimpleOrchestrator

# Disable most logging for cleaner CLI experience
setup_logging(log_level="ERROR")


async def chat_loop(orchestrator: SimpleOrchestrator):
    """
    Run interactive chat loop.

    Args:
        orchestrator: Agent orchestrator
    """
    session_key = "cli_session"
    user_id = "cli_user"

    print("=" * 60)
    print("MiniClaw CLI Chat")
    print("=" * 60)
    print("Type 'exit' or 'quit' to end the session")
    print("Type 'reset' to start a new conversation")
    print("-" * 60)

    while True:
        try:
            # Get user input
            user_input = input("\n You: ").strip()

            if not user_input:
                continue

            # Check for exit commands
            if user_input.lower() in ["exit", "quit", "q"]:
                print("\nGoodbye!")
                break

            # Check for reset command
            if user_input.lower() == "reset":
                # Generate new session key
                import time

                session_key = f"cli_session_{int(time.time())}"
                print("\n[New conversation started]")
                continue

            # Process message
            print("\nAgent: ", end="", flush=True)

            response = await orchestrator.run_conversation(
                session_key=session_key,
                user_message=user_input,
                user_id=user_id,
                channel="cli",
            )

            print(response)

        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}")


def main():
    """Main entry point."""
    # Load settings
    settings = get_settings()

    # Create orchestrator
    orchestrator = SimpleOrchestrator(settings)

    # Run chat loop
    asyncio.run(chat_loop(orchestrator))


if __name__ == "__main__":
    main()
