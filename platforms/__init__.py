"""Platform channel plugins."""

from platforms.base_channel import (
    ChannelCapabilities,
    ChannelPlugin,
    ChannelType,
    MessageContext,
    MessageType,
)
from platforms.channel_registry import ChannelRegistry
from platforms.discord_plugin import DiscordChannelPlugin
from platforms.router import MessageRouter
from platforms.telegram_plugin import TelegramChannelPlugin

__all__ = [
    "ChannelType",
    "MessageType",
    "MessageContext",
    "ChannelCapabilities",
    "ChannelPlugin",
    "ChannelRegistry",
    "TelegramChannelPlugin",
    "DiscordChannelPlugin",
    "MessageRouter",
]
