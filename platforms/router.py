"""
Message router for dispatching messages to the orchestrator.

Routes incoming messages from any channel to the agent orchestrator.
"""

import logging
from typing import Any

from platforms.base_channel import MessageContext

logger = logging.getLogger(__name__)


class MessageRouter:
    """
    Routes messages from channels to the orchestrator.

    Provides a clean separation between channel plugins and agent logic.
    """

    def __init__(self, orchestrator: Any):
        """
        Initialize router.

        Args:
            orchestrator: SimpleOrchestrator instance for processing messages
        """
        self.orchestrator = orchestrator
        self.logger = logging.getLogger("router")

    async def route_message(self, context: MessageContext) -> str:
        """
        Route a message to the orchestrator.

        Args:
            context: Message context from channel

        Returns:
            Response from orchestrator
        """
        self.logger.info(
            f"Routing message from {context.channel} user {context.user_id}: {context.message[:50]}..."
        )

        try:
            # Call orchestrator
            response = await self.orchestrator.run_conversation(
                session_key=context.session_key,
                user_message=context.message,
                user_id=context.user_id,
                channel=context.channel,
            )

            self.logger.info(f"Response generated: {len(response)} characters")

            return response

        except Exception as e:
            self.logger.error(f"Routing failed: {e}", exc_info=True)
            return f"I encountered an error processing your message: {e}"
