"""
Discord channel plugin.

Integrates Discord bot with the MiniClaw agent.
"""

import asyncio
import logging
from typing import Any

import discord
from discord.ext import commands

from platforms.base_channel import (
    ChannelCapabilities,
    ChannelPlugin,
    ChannelType,
    MessageContext,
    MessageType,
)
from platforms.router import MessageRouter

logger = logging.getLogger(__name__)


class DiscordChannelPlugin(ChannelPlugin):
    """
    Discord bot channel plugin.

    Handles incoming messages from Discord and sends responses.
    """

    def __init__(self, bot_token: str, router: MessageRouter, allowed_guilds: list[int] | None = None):
        """
        Initialize Discord plugin.

        Args:
            bot_token: Discord bot token
            router: Message router for processing
            allowed_guilds: Optional list of allowed guild IDs (None = allow all)
        """
        super().__init__(ChannelType.DISCORD, "discord")
        self.bot_token = bot_token
        self.router = router
        self.allowed_guilds = set(allowed_guilds) if allowed_guilds else None

        # Setup bot with intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True

        self.bot = commands.Bot(command_prefix="!", intents=intents)

        # Register event handlers
        self.bot.event(self._on_ready)
        self.bot.event(self._on_message)

    async def start(self) -> None:
        """Start the Discord bot."""
        self.logger.info("Starting Discord bot")
        self._is_running = True

        # Start bot in background task
        asyncio.create_task(self.bot.start(self.bot_token))

        self.logger.info("Discord bot started")

    async def stop(self) -> None:
        """Stop the Discord bot."""
        self.logger.info("Stopping Discord bot")
        self._is_running = False

        await self.bot.close()

        self.logger.info("Discord bot stopped")

    async def send_message(self, context: MessageContext, response: str) -> None:
        """
        Send a message via Discord.

        Args:
            context: Message context (contains channel in platform_data)
            response: Response text to send
        """
        if not context.platform_data:
            return

        channel_id = context.platform_data.get("channel_id")
        if not channel_id:
            self.logger.warning("No channel_id in platform_data, cannot send message")
            return

        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                self.logger.warning(f"Channel {channel_id} not found")
                return

            # Split long messages if needed
            max_length = 2000  # Discord limit
            if len(response) <= max_length:
                await channel.send(response)
            else:
                # Split into chunks
                for i in range(0, len(response), max_length):
                    chunk = response[i : i + max_length]
                    await channel.send(chunk)
                    await asyncio.sleep(0.1)  # Small delay between chunks

        except Exception as e:
            self.logger.error(f"Failed to send Discord message: {e}", exc_info=True)

    def get_capabilities(self) -> ChannelCapabilities:
        """Get Discord channel capabilities."""
        return ChannelCapabilities(
            supports_text=True,
            supports_images=True,
            supports_files=True,
            supports_audio=True,
            supports_video=True,
            supports_reactions=True,
            supports_threads=True,
            supports_buttons=True,
            max_message_length=2000,
        )

    def _is_guild_allowed(self, guild_id: int | None) -> bool:
        """Check if guild is allowed."""
        if self.allowed_guilds is None:
            return True
        if guild_id is None:
            return True  # Allow DMs
        return guild_id in self.allowed_guilds

    async def _on_ready(self) -> None:
        """Handle bot ready event."""
        self.logger.info(f"Discord bot ready: {self.bot.user}")

    async def _on_message(self, message: discord.Message) -> None:
        """Handle incoming messages."""
        # Ignore bot's own messages
        if message.author == self.bot.user:
            return

        # Ignore messages from non-allowed guilds
        guild_id = message.guild.id if message.guild else None
        if not self._is_guild_allowed(guild_id):
            return

        # Only respond to mentions or DMs
        is_dm = isinstance(message.channel, discord.DMChannel)
        is_mentioned = self.bot.user in message.mentions

        if not (is_dm or is_mentioned):
            return

        # Build message context
        user_id = str(message.author.id)
        session_key = f"discord_{user_id}"

        # Remove bot mention from message
        content = message.content
        if is_mentioned:
            content = content.replace(f"<@{self.bot.user.id}>", "").strip()

        message_context = MessageContext(
            user_id=user_id,
            session_key=session_key,
            channel="discord",
            message=content,
            message_type=MessageType.TEXT,
            platform_data={"channel_id": message.channel.id, "message_id": message.id, "guild_id": guild_id},
            metadata={
                "username": str(message.author),
                "display_name": message.author.display_name,
                "is_dm": is_dm,
            },
        )

        # Show typing indicator
        async with message.channel.typing():
            try:
                response = await self.router.route_message(message_context)
                await self.send_message(message_context, response)

            except Exception as e:
                self.logger.error(f"Message processing failed: {e}", exc_info=True)
                await message.channel.send(f"Sorry, I encountered an error: {e}")
