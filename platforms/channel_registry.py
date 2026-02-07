"""
Channel registry for managing channel plugins.

Singleton registry that tracks all active channel plugins.
"""

import logging
from typing import Dict, List

from platforms.base_channel import ChannelPlugin, ChannelType

logger = logging.getLogger(__name__)


class ChannelRegistry:
    """
    Registry for channel plugins.

    Singleton pattern - only one registry exists per application.
    """

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize registry."""
        if not self._initialized:
            self._channels: Dict[str, ChannelPlugin] = {}
            self._initialized = True
            self.logger = logging.getLogger("channel.registry")

    def register(self, channel: ChannelPlugin) -> None:
        """
        Register a channel plugin.

        Args:
            channel: Channel plugin to register

        Raises:
            ValueError: If channel with same name already registered
        """
        if channel.name in self._channels:
            raise ValueError(f"Channel {channel.name} already registered")

        self._channels[channel.name] = channel
        self.logger.info(f"Registered channel: {channel.name} ({channel.channel_type.value})")

    def unregister(self, name: str) -> None:
        """
        Unregister a channel plugin.

        Args:
            name: Channel name to unregister
        """
        if name in self._channels:
            del self._channels[name]
            self.logger.info(f"Unregistered channel: {name}")

    def get(self, name: str) -> ChannelPlugin | None:
        """
        Get channel by name.

        Args:
            name: Channel name

        Returns:
            Channel plugin or None if not found
        """
        return self._channels.get(name)

    def get_by_type(self, channel_type: ChannelType) -> List[ChannelPlugin]:
        """
        Get all channels of a specific type.

        Args:
            channel_type: Channel type to filter by

        Returns:
            List of matching channel plugins
        """
        return [ch for ch in self._channels.values() if ch.channel_type == channel_type]

    def list_all(self) -> List[ChannelPlugin]:
        """
        Get all registered channels.

        Returns:
            List of all channel plugins
        """
        return list(self._channels.values())

    def has(self, name: str) -> bool:
        """
        Check if channel is registered.

        Args:
            name: Channel name

        Returns:
            True if channel is registered
        """
        return name in self._channels

    async def start_all(self) -> None:
        """Start all registered channels."""
        self.logger.info("Starting all channels")

        for channel in self._channels.values():
            try:
                await channel.start()
            except Exception as e:
                self.logger.error(f"Failed to start channel {channel.name}: {e}", exc_info=True)

    async def stop_all(self) -> None:
        """Stop all registered channels."""
        self.logger.info("Stopping all channels")

        for channel in self._channels.values():
            try:
                await channel.stop()
            except Exception as e:
                self.logger.error(f"Failed to stop channel {channel.name}: {e}", exc_info=True)

    def __repr__(self) -> str:
        return f"<ChannelRegistry: {len(self._channels)} channels>"
