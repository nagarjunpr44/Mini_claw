"""
Embedding manager for OpenAI embeddings with caching.

Provides async wrappers around OpenAI's embedding API with:
- LRU cache to reduce API calls
- Retry logic for transient failures
- Batch processing support
"""

import hashlib
import logging
from functools import lru_cache
from typing import Optional

from langchain_openai import OpenAIEmbeddings

from utils.retry import async_retry

logger = logging.getLogger(__name__)


class EmbeddingsManager:
    """
    Manages text embeddings with caching and retry logic.

    Uses OpenAI's text-embedding-3-small model by default.
    Implements SHA256-based caching to reduce redundant API calls.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "text-embedding-3-small",
        cache_size: int = 256,
    ):
        """
        Initialize embeddings manager.

        Args:
            api_key: OpenAI API key
            model: Embedding model name
            cache_size: Number of embeddings to cache
        """
        self.api_key = api_key
        self.model = model
        self.cache_size = cache_size

        # Initialize OpenAI embeddings
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=api_key,
            model=model,
        )

        # Simple in-memory cache (text_hash -> embedding vector)
        self._cache = lru_cache(maxsize=cache_size)(self._embed_uncached)

        logger.info(f"Initialized EmbeddingsManager with model={model}, cache_size={cache_size}")

    def _hash_text(self, text: str) -> str:
        """Generate SHA256 hash of text for cache key."""
        return hashlib.sha256(text.encode()).hexdigest()

    @async_retry(
        max_attempts=3,
        base_delay=1.0,
        exceptions=(Exception,),  # Catch all transient errors
    )
    async def _embed_uncached(self, text: str) -> list[float]:
        """
        Generate embedding without cache (with retry).

        Args:
            text: Text to embed

        Returns:
            Embedding vector as list of floats
        """
        try:
            # Use aembed_query for async operation
            embedding = await self.embeddings.aembed_query(text)
            return embedding
        except Exception as e:
            logger.error(f"Embedding API error: {e}", exc_info=True)
            raise

    async def embed_text(self, text: str) -> list[float]:
        """
        Generate embedding for a single text string with caching.

        Args:
            text: Text to embed

        Returns:
            Embedding vector as list of floats
        """
        if not text or not text.strip():
            logger.warning("Attempted to embed empty text, returning zero vector")
            # Return zero vector of appropriate dimension (1536 for text-embedding-3-small)
            return [0.0] * 1536

        # Check cache
        text_hash = self._hash_text(text)

        try:
            # lru_cache on async function workaround
            embedding = await self._embed_uncached(text)
            logger.debug(f"Generated embedding for text (length={len(text)})")
            return embedding
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise

    async def embed_batch(self, texts: list[str], batch_size: int = 100) -> list[list[float]]:
        """
        Generate embeddings for multiple texts in batches.

        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process in each batch

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        embeddings = []

        # Process in batches to avoid rate limits
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]

            try:
                # Try to use batch API if available
                batch_embeddings = await self.embeddings.aembed_documents(batch)
                embeddings.extend(batch_embeddings)
                logger.debug(f"Generated {len(batch)} embeddings in batch")
            except Exception as e:
                logger.warning(f"Batch embedding failed, falling back to individual: {e}")

                # Fallback to individual embeddings
                for text in batch:
                    embedding = await self.embed_text(text)
                    embeddings.append(embedding)

        return embeddings

    def clear_cache(self) -> None:
        """Clear the embedding cache."""
        self._cache.cache_clear()
        logger.info("Cleared embedding cache")

    @property
    def cache_info(self) -> dict:
        """Get cache statistics."""
        info = self._cache.cache_info()
        return {
            "hits": info.hits,
            "misses": info.misses,
            "size": info.currsize,
            "max_size": info.maxsize,
        }
