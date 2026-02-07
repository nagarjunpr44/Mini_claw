"""
Base channel plugin interface.

Defines the abstract interface that all channel plugins must implement.
Follows the OpenClaw channel plugin pattern.
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any


class ChannelType(str, Enum):
    """Channel types."""

    TELEGRAM = "telegram"
    DISCORD = "discord"
    HTTP = "http"
    CLI = "cli"


class MessageType(str, Enum):
    """Message types supported by channels."""

    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    AUDIO = "audio"
    VIDEO = "video"


@dataclass
class MessageContext:
    """
    Context information for a message.

    Contains all necessary information for routing and processing.
    """

    # Core identifiers
    user_id: str  # Unique user identifier
    session_key: str  # Session key (derived from user_id + channel)
    channel: str  # Channel name (telegram, discord, etc.)

    # Message content
    message: str  # Message text
    message_type: MessageType = MessageType.TEXT

    # Channel-specific context
    platform_data: dict[str, Any] | None = None  # Platform-specific data

    # Metadata
    metadata: dict[str, Any] | None = None


@dataclass
class ChannelCapabilities:
    """
    Capabilities supported by a channel.

    Different channels support different features.
    """

    supports_text: bool = True
    supports_images: bool = False
    supports_files: bool = False
    supports_audio: bool = False
    supports_video: bool = False
    supports_reactions: bool = False
    supports_threads: bool = False
    supports_buttons: bool = False
    max_message_length: int = 4096


class ChannelPlugin(ABC):
    """
    Abstract base class for channel plugins.

    Each channel (Telegram, Discord, etc.) implements this interface.
    """

    def __init__(self, channel_type: ChannelType, name: str):
        """
        Initialize channel plugin.

        Args:
            channel_type: Type of channel
            name: Plugin name
        """
        self.channel_type = channel_type
        self.name = name
        self.logger = logging.getLogger(f"channel.{name}")
        self._is_running = False

    @abstractmethod
    async def start(self) -> None:
        """Start the channel plugin."""
        pass

    @abstractmethod
    async def stop(self) -> None:
        """Stop the channel plugin."""
        pass

    @abstractmethod
    async def send_message(self, context: MessageContext, response: str) -> None:
        """
        Send a message through this channel.

        Args:
            context: Message context (contains routing info)
            response: Response text to send
        """
        pass

    @abstractmethod
    def get_capabilities(self) -> ChannelCapabilities:
        """
        Get channel capabilities.

        Returns:
            Capabilities supported by this channel
        """
        pass

    def is_running(self) -> bool:
        """Check if channel is running."""
        return self._is_running

    async def initialize(self) -> None:
        """
        Initialize channel resources.

        Override this method if you need to initialize resources
        before starting the channel.
        """
        pass

    async def cleanup(self) -> None:
        """
        Cleanup channel resources.

        Override this method if you need to cleanup resources
        after stopping the channel.
        """
        pass

    def __repr__(self) -> str:
        return f"<ChannelPlugin: {self.name} ({self.channel_type.value})>"
