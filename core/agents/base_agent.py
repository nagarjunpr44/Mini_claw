"""
Base agent abstract class.

Provides common interface and utilities for all agents.
"""

import logging
import time
from abc import ABC, abstractmethod

from core.agents.state import AgentState

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all agents in MiniClaw.

    Agents are the atomic units of the orchestration workflow.
    Each agent performs a specific task and updates the state.
    """

    def __init__(self, name: str):
        """
        Initialize agent.

        Args:
            name: Agent name (for logging and routing)
        """
        self.name = name
        self.logger = logging.getLogger(f"agent.{name}")

    @abstractmethod
    async def arun(self, state: AgentState) -> AgentState:
        """
        Execute agent logic.

        Args:
            state: Current agent state

        Returns:
            Updated agent state
        """
        pass

    async def execute_with_timing(self, state: AgentState) -> tuple[AgentState, float]:
        """
        Execute agent with timing measurement.

        Args:
            state: Current agent state

        Returns:
            Tuple of (updated_state, execution_time)
        """
        start_time = time.time()

        self.logger.info(f"Agent {self.name} starting")

        try:
            updated_state = await self.arun(state)
            execution_time = time.time() - start_time

            self.logger.info(f"Agent {self.name} completed in {execution_time:.2f}s")

            return updated_state, execution_time

        except Exception as e:
            execution_time = time.time() - start_time
            self.logger.error(
                f"Agent {self.name} failed after {execution_time:.2f}s: {e}", exc_info=True
            )
            raise

    def __repr__(self) -> str:
        return f"<Agent: {self.name}>"
