"""
Custom exception classes for MiniClaw.

Provides specific exception types for better error handling and debugging.
"""


class MiniClawError(Exception):
    """Base exception for all MiniClaw errors."""

    pass


class SessionNotFoundError(MiniClawError):
    """Raised when a session cannot be found."""

    def __init__(self, session_key: str):
        self.session_key = session_key
        super().__init__(f"Session not found: {session_key}")


class SkillExecutionError(MiniClawError):
    """Raised when a skill fails to execute."""

    def __init__(self, skill_name: str, reason: str):
        self.skill_name = skill_name
        self.reason = reason
        super().__init__(f"Skill '{skill_name}' failed: {reason}")


class SkillNotFoundError(MiniClawError):
    """Raised when a requested skill is not registered."""

    def __init__(self, skill_name: str):
        self.skill_name = skill_name
        super().__init__(f"Skill not found: {skill_name}")


class SkillTimeoutError(MiniClawError):
    """Raised when a skill execution times out."""

    def __init__(self, skill_name: str, timeout: int):
        self.skill_name = skill_name
        self.timeout = timeout
        super().__init__(f"Skill '{skill_name}' timed out after {timeout}s")


class ChannelPluginError(MiniClawError):
    """Raised when a channel plugin encounters an error."""

    def __init__(self, channel_id: str, reason: str):
        self.channel_id = channel_id
        self.reason = reason
        super().__init__(f"Channel '{channel_id}' error: {reason}")


class ChannelNotFoundError(MiniClawError):
    """Raised when a channel plugin is not registered."""

    def __init__(self, channel_id: str):
        self.channel_id = channel_id
        super().__init__(f"Channel not found: {channel_id}")


class LLMProviderError(MiniClawError):
    """Raised when an LLM provider encounters an error."""

    def __init__(self, provider: str, reason: str):
        self.provider = provider
        self.reason = reason
        super().__init__(f"LLM provider '{provider}' error: {reason}")


class GitCommitError(MiniClawError):
    """Raised when a git commit fails."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(f"Git commit failed: {reason}")


class MemoryError(MiniClawError):
    """Raised when memory operations fail."""

    def __init__(self, operation: str, reason: str):
        self.operation = operation
        self.reason = reason
        super().__init__(f"Memory {operation} failed: {reason}")


class ConfigurationError(MiniClawError):
    """Raised when configuration is invalid or missing."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(f"Configuration error: {reason}")
