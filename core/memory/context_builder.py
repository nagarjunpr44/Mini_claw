"""
Hybrid context builder for AI agents.

Combines three sources of memory:
1. Long-term curated facts (memory.md)
2. Recent conversation history (daily markdown logs)
3. RAG-retrieved relevant knowledge (vector store)
"""

import logging
from typing import Optional

from core.memory.session_store import SessionStore
from core.memory.vector_store import VectorStore

logger = logging.getLogger(__name__)


class ContextBuilder:
    """
    Builds context for LLM by combining multiple memory sources.

    Uses a hybrid approach inspired by both OpenClaw (markdown memory)
    and ClawdBot (RAG + semantic search).
    """

    def __init__(
        self,
        session_store: SessionStore,
        vector_store: VectorStore,
        max_tokens: int = 4000,
        rag_top_k: int = 5,
        rag_similarity_threshold: float = 0.7,
    ):
        """
        Initialize context builder.

        Args:
            session_store: SessionStore instance
            vector_store: VectorStore instance for RAG
            max_tokens: Maximum tokens in context (rough estimate)
            rag_top_k: Number of RAG results to include
            rag_similarity_threshold: Minimum similarity score for RAG results
        """
        self.session_store = session_store
        self.vector_store = vector_store
        self.max_tokens = max_tokens
        self.rag_top_k = rag_top_k
        self.rag_similarity_threshold = rag_similarity_threshold

    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate token count (rough approximation: 1 token ≈ 4 characters).

        Args:
            text: Text to estimate

        Returns:
            Estimated token count
        """
        return len(text) // 4

    def _truncate_to_tokens(self, text: str, max_tokens: int) -> str:
        """
        Truncate text to approximately fit within token limit.

        Args:
            text: Text to truncate
            max_tokens: Maximum tokens

        Returns:
            Truncated text
        """
        max_chars = max_tokens * 4
        if len(text) <= max_chars:
            return text

        return text[:max_chars] + "\n\n[... truncated ...]"

    async def build_context(
        self,
        session_key: str,
        user_query: str,
        include_rag: bool = True,
        max_recent_messages: int = 10,
    ) -> str:
        """
        Build comprehensive context from all memory sources.

        Args:
            session_key: Session identifier
            user_query: Current user query (for RAG search)
            include_rag: Whether to include RAG results
            max_recent_messages: Number of recent messages to include

        Returns:
            Formatted context string
        """
        context_parts = []

        # 1. Load long-term memory facts
        try:
            memory_facts = await self.session_store.get_memory_facts(session_key)
            if memory_facts:
                context_parts.append("# What I Remember About You\n")
                for fact in memory_facts[-20:]:  # Limit to 20 most recent facts
                    context_parts.append(f"- {fact}\n")
                context_parts.append("\n")
                logger.debug(f"Loaded {len(memory_facts)} memory facts")
        except Exception as e:
            logger.warning(f"Failed to load memory facts: {e}")

        # 2. Load recent conversation history
        try:
            recent_messages = await self.session_store.get_messages(
                session_key, limit=max_recent_messages
            )
            if recent_messages:
                context_parts.append("# Recent Conversation\n\n")
                # Reverse to show oldest first
                for msg in reversed(recent_messages):
                    role_display = msg.role.capitalize()
                    context_parts.append(f"**{role_display}:** {msg.content}\n\n")
                logger.debug(f"Loaded {len(recent_messages)} recent messages")
        except Exception as e:
            logger.warning(f"Failed to load recent messages: {e}")

        # 3. Semantic search for relevant knowledge (RAG)
        if include_rag:
            try:
                rag_results = await self.vector_store.similarity_search(
                    query=user_query, k=self.rag_top_k
                )

                # Filter by similarity threshold
                relevant_results = [
                    r for r in rag_results if r["score"] >= self.rag_similarity_threshold
                ]

                if relevant_results:
                    context_parts.append("# Relevant Knowledge\n\n")
                    for i, result in enumerate(relevant_results, 1):
                        score = result["score"]
                        content = result["content"]
                        metadata = result.get("metadata", {})

                        # Add source info if available
                        source_info = ""
                        if "timestamp" in metadata:
                            source_info = f" (from {metadata['timestamp']})"

                        context_parts.append(f"**[{i}]**{source_info}: {content}\n\n")

                    logger.debug(f"Loaded {len(relevant_results)} RAG results")
            except Exception as e:
                logger.warning(f"Failed to perform RAG search: {e}")

        # Combine all parts
        full_context = "".join(context_parts)

        # Truncate if exceeds max tokens
        estimated_tokens = self._estimate_tokens(full_context)
        if estimated_tokens > self.max_tokens:
            logger.warning(
                f"Context exceeds max tokens ({estimated_tokens} > {self.max_tokens}), truncating"
            )
            full_context = self._truncate_to_tokens(full_context, self.max_tokens)

        return full_context

    async def should_use_rag(self, user_query: str) -> bool:
        """
        Heuristic to determine if RAG would be helpful for this query.

        Args:
            user_query: User's question

        Returns:
            True if RAG should be used
        """
        # Simple keyword-based heuristic
        rag_indicators = [
            "what did",
            "do you remember",
            "tell me about",
            "find",
            "search",
            "look for",
            "when did",
            "show me",
            "history",
            "previous",
            "earlier",
            "before",
        ]

        query_lower = user_query.lower()
        return any(indicator in query_lower for indicator in rag_indicators)
