"""
Simple orchestrator for running the agent workflow.

This is a basic orchestrator that runs the unified agent.
Structured to be replaced with LangGraph StateGraph in the future.
"""

import logging
from typing import Any

from core.agents.state import AgentState
from core.agents.unified_agent import UnifiedAgent
from core.llm.provider import LLMFactory
from core.memory.context_builder import ContextBuilder
from core.memory.embeddings_manager import EmbeddingsManager
from core.memory.session_store import SessionStore
from core.memory.vector_store import VectorStore
from core.skills.skill_manager import SkillManager
from utils.git_helper import auto_commit

logger = logging.getLogger(__name__)


class SimpleOrchestrator:
    """
    Simple orchestrator for single-agent workflow.

    Coordinates:
    - Session management
    - Agent execution
    - Message persistence
    - Git auto-commit
    """

    def __init__(self, settings: Any):
        """
        Initialize orchestrator.

        Args:
            settings: Application settings
        """
        self.settings = settings

        # Initialize components
        self.session_store = SessionStore(settings.sessions_dir)

        # Initialize embeddings and vector store
        self.embeddings_manager = EmbeddingsManager(
            api_key=settings.llm.openai_api_key,
            model=settings.llm.openai_embedding_model,
            cache_size=settings.memory.embedding_cache_size,
        )

        self.vector_store = VectorStore(
            persist_dir=settings.chromadb_dir,
            collection_name="miniclaw_knowledge",
            embeddings_manager=self.embeddings_manager,
        )

        # Initialize context builder
        self.context_builder = ContextBuilder(
            session_store=self.session_store,
            vector_store=self.vector_store,
            max_tokens=settings.memory.max_context_tokens,
            rag_top_k=settings.memory.rag_top_k,
            rag_similarity_threshold=settings.memory.rag_similarity_threshold,
        )

        # Initialize skill manager
        self.skill_manager = SkillManager(
            skills_dir=settings.data_dir.parent / "skills",
            default_timeout=settings.agent.skill_execution_timeout,
        )

        # Discover and register skills
        skill_count = self.skill_manager.discover_and_register_skills()
        logger.info(f"Loaded {skill_count} skills")

        # Initialize LLM provider
        self.llm_provider = LLMFactory.get_provider(
            provider_name=settings.llm.default_provider,
            api_key=(
                settings.llm.openai_api_key
                if settings.llm.default_provider == "openai"
                else settings.llm.anthropic_api_key
            ),
            model=(
                settings.llm.openai_model
                if settings.llm.default_provider == "openai"
                else settings.llm.anthropic_model
            ),
        )

        # Initialize unified agent
        self.agent = UnifiedAgent(
            llm_provider=self.llm_provider,
            skill_manager=self.skill_manager,
            context_builder=self.context_builder,
            session_store=self.session_store,
            settings=settings,
        )

        logger.info("SimpleOrchestrator initialized")

    async def run_conversation(
        self, session_key: str, user_message: str, user_id: str, channel: str = "unknown"
    ) -> str:
        """
        Run a conversation turn.

        Args:
            session_key: Session identifier
            user_message: User's message
            user_id: User identifier
            channel: Channel name (telegram, discord, http)

        Returns:
            Assistant's response
        """
        logger.info(f"Running conversation for session {session_key}")

        try:
            # Create session if it doesn't exist
            if not await self.session_store.session_exists(session_key):
                await self.session_store.create_session(
                    session_key=session_key, user_id=user_id, channel=channel
                )

            # Append user message
            await self.session_store.append_message(
                session_key=session_key, role="user", content=user_message
            )

            # Build initial state
            state: AgentState = {
                "messages": [{"role": "user", "content": user_message}],
                "session_key": session_key,
                "user_id": user_id,
                "context": None,
                "current_intent": None,
                "plan": [],
                "skill_results": {},
                "final_response": None,
                "next_agent": None,
                "metadata": {},
                "iteration_count": 0,
            }

            # Run agent
            updated_state, execution_time = await self.agent.execute_with_timing(state)

            # Get final response
            final_response = updated_state.get(
                "final_response", "I apologize, but I couldn't generate a response."
            )

            # Append assistant message
            await self.session_store.append_message(
                session_key=session_key,
                role="assistant",
                content=final_response,
                metadata={
                    "execution_time": execution_time,
                    "skills_used": list(updated_state.get("skill_results", {}).keys()),
                },
            )

            # Auto-commit if enabled
            if self.settings.git_config.auto_commit:
                if self.settings.git_config.commit_frequency == "per_message":
                    try:
                        await auto_commit(
                            message=f"Session {session_key}: new message",
                            files=[f"data/sessions/{session_key}/"],
                        )
                    except Exception as e:
                        logger.warning(f"Git auto-commit failed: {e}")

            logger.info(f"Conversation completed in {execution_time:.2f}s")

            return final_response

        except Exception as e:
            logger.error(f"Conversation failed: {e}", exc_info=True)
            return f"I encountered an error: {e}"
