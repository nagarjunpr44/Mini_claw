"""
Telegram channel plugin.

Integrates Telegram bot with the MiniClaw agent.
"""

import asyncio
import logging
import re
from typing import Any

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from platforms.base_channel import (
    ChannelCapabilities,
    ChannelPlugin,
    ChannelType,
    MessageContext,
    MessageType,
)
from platforms.router import MessageRouter
from platforms.telegram_formatter import TravelResponseFormatter

logger = logging.getLogger(__name__)


class TelegramChannelPlugin(ChannelPlugin):
    """
    Telegram bot channel plugin.

    Handles incoming messages from Telegram and sends responses.
    """

    def __init__(self, bot_token: str, router: MessageRouter, allowed_users: list[str] | None = None):
        """
        Initialize Telegram plugin.

        Args:
            bot_token: Telegram bot token
            router: Message router for processing
            allowed_users: Optional list of allowed user IDs (None = allow all)
        """
        super().__init__(ChannelType.TELEGRAM, "telegram")
        self.bot_token = bot_token
        self.router = router
        self.allowed_users = set(allowed_users) if allowed_users else None
        self.application: Application | None = None
        self.travel_formatter = TravelResponseFormatter()

    def _clean_markdown_for_telegram(self, text: str) -> str:
        """
        Clean markdown formatting to make it Telegram-compatible.
        
        Telegram Markdown supports: *bold*, _italic_, [text](URL), `code`, ```code blocks```
        But does NOT support: ## headers, --- dividers, etc.
        
        Args:
            text: Raw markdown text
            
        Returns:
            Cleaned text with Telegram-compatible markdown only
        """
        # Remove markdown headers (## Header -> *Header*)
        text = re.sub(r'^#{1,6}\s+(.+)$', r'*\1*', text, flags=re.MULTILINE)
        
        # Remove horizontal rules
        text = re.sub(r'^[-*_]{3,}$', '', text, flags=re.MULTILINE)
        
        # Remove multiple consecutive newlines (keep max 2)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()

    async def initialize(self) -> None:
        """Initialize Telegram bot application."""
        self.logger.info("Initializing Telegram bot")

        # Create application
        self.application = Application.builder().token(self.bot_token).build()

        # Add handlers
        self.application.add_handler(CommandHandler("start", self._handle_start))
        self.application.add_handler(CommandHandler("help", self._handle_help))
        self.application.add_handler(CommandHandler("reset", self._handle_reset))
        self.application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_message)
        )

        self.logger.info("Telegram bot initialized")

    async def start(self) -> None:
        """Start the Telegram bot."""
        await self.initialize()

        if not self.application:
            raise RuntimeError("Application not initialized")

        self.logger.info("Starting Telegram bot")
        self._is_running = True

        # Start polling in background
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling(allowed_updates=Update.ALL_TYPES)

        self.logger.info("Telegram bot started")

    async def stop(self) -> None:
        """Stop the Telegram bot."""
        if not self.application:
            return

        self.logger.info("Stopping Telegram bot")
        self._is_running = False

        await self.application.updater.stop()
        await self.application.stop()
        await self.application.shutdown()

        self.logger.info("Telegram bot stopped")

    async def send_message(self, context: MessageContext, response: str) -> None:
        """
        Send a message via Telegram with enhanced travel formatting.

        Args:
            context: Message context (contains chat_id in platform_data)
            response: Response text to send
        """
        if not self.application or not context.platform_data:
            return

        chat_id = context.platform_data.get("chat_id")
        if not chat_id:
            self.logger.warning("No chat_id in platform_data, cannot send message")
            return

        try:
            # Detect travel responses and add rich formatting
            reply_markup = None
            if self._is_travel_response(response):
                # Create inline keyboard for travel actions
                reply_markup = self._create_travel_keyboard(response)
            
            # Clean markdown for Telegram compatibility
            cleaned_response = self._clean_markdown_for_telegram(response)
            
            # Split long messages if needed
            max_length = self.get_capabilities().max_message_length
            if len(cleaned_response) <= max_length:
                await self.application.bot.send_message(
                    chat_id=chat_id,
                    text=cleaned_response,
                    parse_mode="Markdown",
                    reply_markup=reply_markup
                )
            else:
                # Split into chunks
                for i in range(0, len(cleaned_response), max_length):
                    chunk = cleaned_response[i : i + max_length]
                    await self.application.bot.send_message(
                        chat_id=chat_id, text=chunk, parse_mode="Markdown"
                    )
                    await asyncio.sleep(0.1)  # Small delay between chunks

        except Exception as e:
            self.logger.error(f"Failed to send Telegram message: {e}", exc_info=True)

    def get_capabilities(self) -> ChannelCapabilities:
        """Get Telegram channel capabilities."""
        return ChannelCapabilities(
            supports_text=True,
            supports_images=True,
            supports_files=True,
            supports_audio=True,
            supports_video=True,
            supports_reactions=False,
            supports_threads=False,
            supports_buttons=True,
            max_message_length=4096,
        )

    def _is_user_allowed(self, user_id: str) -> bool:
        """Check if user is allowed to use the bot."""
        if self.allowed_users is None:
            return True
        return user_id in self.allowed_users
    
    def _is_travel_response(self, response: str) -> bool:
        """Detect if response is travel-related."""
        travel_indicators = [
            '✈️', '🏨', '🧳', 'flight', 'hotel', 'trip', 'travel',
            'booking', 'destination', 'departure', 'arrival'
        ]
        response_lower = response.lower()
        return any(indicator in response_lower for indicator in travel_indicators)
    
    def _create_travel_keyboard(self, response: str) -> InlineKeyboardMarkup:
        """Create inline keyboard for travel actions."""
        keyboard = []
        
        # Always add view details button
        keyboard.append([
            InlineKeyboardButton(
                "🔍 View Full Itinerary",
                url="https://miniclaw.com/travel"
            )
        ])
        
        # Add booking buttons if flight/hotel info detected
        booking_row = []
        if 'flight' in response.lower() or '✈️' in response:
            booking_row.append(
                InlineKeyboardButton(
                    "✈️ Book Flights",
                    url="https://miniclaw.com/travel/flights"
                )
            )
        
        if 'hotel' in response.lower() or '🏨' in response:
            booking_row.append(
                InlineKeyboardButton(
                    "🏨 Book Hotels",
                    url="https://miniclaw.com/travel/hotels"
                )
            )
        
        if booking_row:
            keyboard.append(booking_row)
        
        # Add modify search button
        keyboard.append([
            InlineKeyboardButton(
                "🔄 Modify Search",
                callback_data="modify_travel_search"
            )
        ])
        
        return InlineKeyboardMarkup(keyboard)

    async def _handle_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /start command."""
        if not update.effective_user or not update.effective_chat:
            return

        user_id = str(update.effective_user.id)

        if not self._is_user_allowed(user_id):
            await update.message.reply_text("Sorry, you are not authorized to use this bot.")
            return

        welcome_message = """Welcome to MiniClaw! 🤖

I'm your AI assistant. I can help you with:
- Web search and browsing
- File operations
- Shell commands
- Note-taking and todos
- Data processing (CSV, JSON)

Just send me a message and I'll help you out!

Commands:
/help - Show this help message
/reset - Start a new conversation
"""

        await update.message.reply_text(welcome_message)

    async def _handle_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /help command."""
        help_message = """Available commands:
/start - Start the bot
/help - Show this help
/reset - Reset the conversation

I have the following capabilities:
- Web search and scraping
- Browser automation
- File operations (in workspace)
- Shell commands (safe commands only)
- Notes and todos management
- CSV and JSON processing

Just tell me what you need and I'll do my best to help!"""

        await update.message.reply_text(help_message)

    async def _handle_reset(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /reset command."""
        # TODO: Implement session reset
        await update.message.reply_text("Conversation reset. Starting fresh!")

    async def _keep_typing(self, chat) -> None:
        """Keep typing indicator alive every 4 seconds until cancelled."""
        try:
            while True:
                await asyncio.sleep(4)
                await chat.send_action("typing")
        except asyncio.CancelledError:
            pass

    async def _handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle incoming text messages."""
        if not update.effective_user or not update.effective_chat or not update.message:
            return

        user_id = str(update.effective_user.id)

        if not self._is_user_allowed(user_id):
            await update.message.reply_text("Sorry, you are not authorized to use this bot.")
            return

        message_text = update.message.text or ""

        # Build message context
        message_context = MessageContext(
            user_id=user_id,
            session_key=f"telegram_{user_id}",
            channel="telegram",
            message=message_text,
            message_type=MessageType.TEXT,
            platform_data={"chat_id": update.effective_chat.id, "message_id": update.message.message_id},
            metadata={"username": update.effective_user.username, "first_name": update.effective_user.first_name},
        )

        # Show typing indicator
        await update.effective_chat.send_action("typing")

        # Route message through orchestrator with typing refresh
        try:
            # Start typing refresh task for long-running queries
            typing_task = asyncio.create_task(
                self._keep_typing(update.effective_chat)
            )
            
            response = await self.router.route_message(message_context)
            
            # Cancel typing refresh
            typing_task.cancel()
            try:
                await typing_task
            except asyncio.CancelledError:
                pass
            
            await self.send_message(message_context, response)

        except Exception as e:
            self.logger.error(f"Message processing failed: {e}", exc_info=True)
            await update.message.reply_text(f"Sorry, I encountered an error: {e}")
