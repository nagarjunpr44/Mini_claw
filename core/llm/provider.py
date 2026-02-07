"""
LLM provider abstraction layer.

Supports multiple LLM providers (OpenAI, Anthropic) with a unified interface.
Allows easy switching between providers for different tasks.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from utils.exceptions import LLMProviderError
from utils.retry import async_retry

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    def __init__(self, model: str, temperature: float = 0.7):
        """
        Initialize LLM provider.

        Args:
            model: Model name/identifier
            temperature: Sampling temperature (0.0-1.0)
        """
        self.model = model
        self.temperature = temperature

    @abstractmethod
    async def agenerate(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> dict:
        """
        Generate a response from the LLM.

        Args:
            messages: List of message dicts with 'role' and 'content'
            tools: Optional list of tool definitions
            temperature: Optional temperature override
            max_tokens: Optional max tokens override

        Returns:
            Dict with 'content' and optionally 'tool_calls'
        """
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Get provider name."""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI LLM provider using langchain-openai."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o",
        temperature: float = 0.7,
    ):
        """
        Initialize OpenAI provider.

        Args:
            api_key: OpenAI API key
            model: Model name (default: gpt-4o)
            temperature: Sampling temperature
        """
        super().__init__(model, temperature)
        self.api_key = api_key

        self.llm = ChatOpenAI(
            openai_api_key=api_key, model=model, temperature=temperature, streaming=False
        )

        logger.info(f"Initialized OpenAI provider with model={model}")

    @property
    def provider_name(self) -> str:
        return "openai"

    def _convert_messages(self, messages: list[dict]) -> list[BaseMessage]:
        """Convert message dicts to LangChain message objects."""
        lc_messages = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            elif role == "user":
                lc_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                # Import here to avoid circular dependency
                from langchain_core.messages import AIMessage

                lc_messages.append(AIMessage(content=content))

        return lc_messages

    @async_retry(max_attempts=3, base_delay=1.0, exceptions=(Exception,))
    async def agenerate(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> dict:
        """Generate response using OpenAI."""
        try:
            # Convert messages
            lc_messages = self._convert_messages(messages)

            # Prepare kwargs
            kwargs = {}
            if temperature is not None:
                kwargs["temperature"] = temperature
            if max_tokens is not None:
                kwargs["max_tokens"] = max_tokens

            # Bind tools if provided
            if tools:
                llm = self.llm.bind_tools(tools, **kwargs)
            else:
                if kwargs:
                    llm = self.llm.bind(**kwargs)
                else:
                    llm = self.llm

            # Generate
            response = await llm.ainvoke(lc_messages)

            # Extract content and tool calls
            result = {"content": response.content}

            # Check for tool calls
            if hasattr(response, "tool_calls") and response.tool_calls:
                result["tool_calls"] = response.tool_calls

            logger.debug(f"OpenAI generation successful, length={len(result['content'])}")
            return result

        except Exception as e:
            logger.error(f"OpenAI generation failed: {e}", exc_info=True)
            raise LLMProviderError("openai", str(e))


class AnthropicProvider(LLMProvider):
    """Anthropic LLM provider using langchain-anthropic."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-20250514",
        temperature: float = 0.7,
    ):
        """
        Initialize Anthropic provider.

        Args:
            api_key: Anthropic API key
            model: Model name (default: claude-sonnet-4)
            temperature: Sampling temperature
        """
        super().__init__(model, temperature)
        self.api_key = api_key

        self.llm = ChatAnthropic(
            anthropic_api_key=api_key, model=model, temperature=temperature
        )

        logger.info(f"Initialized Anthropic provider with model={model}")

    @property
    def provider_name(self) -> str:
        return "anthropic"

    def _convert_messages(self, messages: list[dict]) -> list[BaseMessage]:
        """Convert message dicts to LangChain message objects."""
        lc_messages = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            elif role == "user":
                lc_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                from langchain_core.messages import AIMessage

                lc_messages.append(AIMessage(content=content))

        return lc_messages

    @async_retry(max_attempts=3, base_delay=1.0, exceptions=(Exception,))
    async def agenerate(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> dict:
        """Generate response using Anthropic."""
        try:
            # Convert messages
            lc_messages = self._convert_messages(messages)

            # Prepare kwargs
            kwargs = {}
            if temperature is not None:
                kwargs["temperature"] = temperature
            if max_tokens is not None:
                kwargs["max_tokens"] = max_tokens

            # Bind tools if provided
            if tools:
                llm = self.llm.bind_tools(tools, **kwargs)
            else:
                if kwargs:
                    llm = self.llm.bind(**kwargs)
                else:
                    llm = self.llm

            # Generate
            response = await llm.ainvoke(lc_messages)

            # Extract content and tool calls
            result = {"content": response.content}

            # Check for tool calls
            if hasattr(response, "tool_calls") and response.tool_calls:
                result["tool_calls"] = response.tool_calls

            logger.debug(f"Anthropic generation successful, length={len(result['content'])}")
            return result

        except Exception as e:
            logger.error(f"Anthropic generation failed: {e}", exc_info=True)
            raise LLMProviderError("anthropic", str(e))


class LLMFactory:
    """Factory for creating LLM provider instances."""

    @staticmethod
    def get_provider(
        provider_name: str,
        api_key: str,
        model: Optional[str] = None,
        temperature: float = 0.7,
    ) -> LLMProvider:
        """
        Get LLM provider instance.

        Args:
            provider_name: Provider name ("openai" or "anthropic")
            api_key: API key for the provider
            model: Optional model name (uses provider default if None)
            temperature: Sampling temperature

        Returns:
            LLMProvider instance

        Raises:
            ValueError: If provider_name is invalid
        """
        if provider_name.lower() == "openai":
            return OpenAIProvider(
                api_key=api_key,
                model=model or "gpt-4o",
                temperature=temperature,
            )
        elif provider_name.lower() == "anthropic":
            return AnthropicProvider(
                api_key=api_key,
                model=model or "claude-sonnet-4-20250514",
                temperature=temperature,
            )
        else:
            raise ValueError(
                f"Unknown LLM provider: {provider_name}. Supported: openai, anthropic"
            )
