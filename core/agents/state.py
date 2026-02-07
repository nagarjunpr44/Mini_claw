"""
Agent state definition for LangGraph-compatible orchestration.

Defines the state structure passed between agents in the workflow.
Currently used with a simple single-agent orchestrator, but structured
to support future LangGraph multi-agent upgrade.
"""

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    """
    State passed between agents in the orchestration workflow.

    This structure supports both single-agent and future multi-agent workflows.
    """

    # Input/output messages
    messages: list[dict]  # List of {role, content} dicts

    # Session context
    session_key: str
    user_id: str

    # Memory context
    context: str | None  # Built context from memory/RAG

    # Planning
    current_intent: str | None  # Detected user intent
    plan: list[str]  # List of planned steps

    # Execution
    skill_results: dict[str, Any]  # Results from executed skills

    # Final output
    final_response: str | None  # Final response to user

    # Routing
    next_agent: str | None  # Which agent to run next

    # Metadata
    metadata: dict[str, Any]  # Additional metadata
    iteration_count: int  # Number of iterations (prevent infinite loops)
