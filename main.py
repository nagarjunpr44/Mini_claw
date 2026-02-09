#!/usr/bin/env python3
"""
MiniClaw - Production-Grade AI Assistant

Main entry point for running MiniClaw with different frontends.
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from api.app import create_app
from config.logging_config import setup_logging
from config.settings import get_settings
from core.agents.orchestrator_factory import OrchestratorFactory
from core.orchestrator.simple_orchestrator import SimpleOrchestrator
from platforms.channel_registry import ChannelRegistry
from platforms.discord_plugin import DiscordChannelPlugin
from platforms.router import MessageRouter
from platforms.telegram_plugin import TelegramChannelPlugin

logger = logging.getLogger(__name__)


async def run_telegram(orchestrator: SimpleOrchestrator, settings):
    """Run Telegram bot."""
    logger.info("Starting Telegram bot")

    if not settings.telegram_bot_token:
        logger.error("Telegram bot token not configured")
        sys.exit(1)

    # Create router
    router = MessageRouter(orchestrator)

    # Create and register Telegram plugin
    telegram = TelegramChannelPlugin(
        bot_token=settings.telegram_bot_token,
        router=router,
    )

    registry = ChannelRegistry()
    registry.register(telegram)

    try:
        await telegram.start()

        # Keep running
        logger.info("Telegram bot running. Press Ctrl+C to stop.")
        while telegram.is_running():
            await asyncio.sleep(1)

    except KeyboardInterrupt:
        logger.info("Shutting down Telegram bot")
        await telegram.stop()


async def run_discord(orchestrator: SimpleOrchestrator, settings):
    """Run Discord bot."""
    logger.info("Starting Discord bot")

    if not settings.discord_bot_token:
        logger.error("Discord bot token not configured")
        sys.exit(1)

    # Create router
    router = MessageRouter(orchestrator)

    # Create and register Discord plugin
    discord_bot = DiscordChannelPlugin(
        bot_token=settings.discord_bot_token,
        router=router,
    )

    registry = ChannelRegistry()
    registry.register(discord_bot)

    try:
        await discord_bot.start()

        # Keep running
        logger.info("Discord bot running. Press Ctrl+C to stop.")
        while discord_bot.is_running():
            await asyncio.sleep(1)

    except KeyboardInterrupt:
        logger.info("Shutting down Discord bot")
        await discord_bot.stop()


async def run_api(orchestrator: SimpleOrchestrator, settings):
    """Run FastAPI server."""
    import uvicorn

    logger.info("Starting FastAPI server")

    app = create_app(orchestrator, settings)

    config = uvicorn.Config(
        app,
        host=settings.api.host,
        port=settings.api.port,
        log_level="info",
    )
    server = uvicorn.Server(config)

    try:
        await server.serve()
    except KeyboardInterrupt:
        logger.info("Shutting down API server")


async def run_all(orchestrator: SimpleOrchestrator, settings):
    """Run all frontends."""
    logger.info("Starting all frontends")

    tasks = []

    # Start Telegram if configured
    if settings.telegram_bot_token:
        router_telegram = MessageRouter(orchestrator)
        telegram = TelegramChannelPlugin(
            bot_token=settings.telegram_bot_token,
            router=router_telegram,
        )
        registry = ChannelRegistry()
        registry.register(telegram)
        await telegram.start()
        tasks.append(asyncio.create_task(_keep_running(telegram, "Telegram")))

    # Start Discord if configured
    if settings.discord_bot_token:
        router_discord = MessageRouter(orchestrator)
        discord_bot = DiscordChannelPlugin(
            bot_token=settings.discord_bot_token,
            router=router_discord,
        )
        registry = ChannelRegistry()
        registry.register(discord_bot)
        await discord_bot.start()
        tasks.append(asyncio.create_task(_keep_running(discord_bot, "Discord")))

    # Start API
    import uvicorn

    app = create_app(orchestrator, settings)
    config = uvicorn.Config(
        app,
        host=settings.api.host,
        port=settings.api.port,
        log_level="info",
    )
    server = uvicorn.Server(config)
    tasks.append(asyncio.create_task(server.serve()))

    try:
        logger.info("All frontends running. Press Ctrl+C to stop.")
        await asyncio.gather(*tasks)
    except KeyboardInterrupt:
        logger.info("Shutting down all frontends")


async def _keep_running(channel, name):
    """Keep a channel running."""
    try:
        while channel.is_running():
            await asyncio.sleep(1)
    except Exception as e:
        logger.error(f"{name} error: {e}", exc_info=True)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="MiniClaw - Production-Grade AI Assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--telegram",
        action="store_true",
        help="Run Telegram bot",
    )
    parser.add_argument(
        "--discord",
        action="store_true",
        help="Run Discord bot",
    )
    parser.add_argument(
        "--api",
        action="store_true",
        help="Run HTTP API server",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all frontends",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO)",
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(log_level=args.log_level)

    # Load settings
    settings = get_settings()

    logger.info("=" * 60)
    logger.info("MiniClaw - Production-Grade AI Assistant")
    logger.info("=" * 60)

    # Create orchestrator based on configuration
    orchestrator_type = settings.orchestration.orchestrator_type
    logger.info(f"Orchestrator type: {orchestrator_type}")
    
    orchestrator = OrchestratorFactory.create(settings, logger)

    # Determine what to run
    if args.all:
        asyncio.run(run_all(orchestrator, settings))
    elif args.telegram:
        asyncio.run(run_telegram(orchestrator, settings))
    elif args.discord:
        asyncio.run(run_discord(orchestrator, settings))
    elif args.api:
        asyncio.run(run_api(orchestrator, settings))
    else:
        parser.print_help()
        print("\nExample usage:")
        print("  python main.py --telegram    # Run Telegram bot")
        print("  python main.py --discord     # Run Discord bot")
        print("  python main.py --api         # Run HTTP API server")
        print("  python main.py --all         # Run all frontends")


if __name__ == "__main__":
    main()
