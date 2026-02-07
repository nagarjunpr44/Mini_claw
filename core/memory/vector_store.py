"""
ChromaDB vector store wrapper for RAG (Retrieval-Augmented Generation).

Provides semantic search over knowledge base documents with:
- Persistent storage to disk
- Metadata filtering
- Asynchronous interface (wraps sync ChromaDB client)
"""

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from core.memory.embeddings_manager import EmbeddingsManager

logger = logging.getLogger(__name__)


class VectorStore:
    """
    Wrapper around ChromaDB for semantic search.

    Uses embeddings_manager for generating vectors and ChromaDB
    for persistent storage and similarity search.
    """

    def __init__(
        self,
        persist_dir: Path,
        collection_name: str,
        embeddings_manager: EmbeddingsManager,
    ):
        """
        Initialize vector store.

        Args:
            persist_dir: Directory for ChromaDB persistence
            collection_name: Name of the collection
            embeddings_manager: EmbeddingsManager instance for generating embeddings
        """
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self.embeddings_manager = embeddings_manager

        # Create persist directory
        persist_dir.mkdir(parents=True, exist_ok=True)

        # Initialize ChromaDB client (synchronous)
        self.client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},  # Use cosine similarity
        )

        logger.info(
            f"Initialized VectorStore: collection={collection_name}, "
            f"persist_dir={persist_dir}, count={self.collection.count()}"
        )

    async def add_documents(
        self,
        docs: list[str],
        metadatas: Optional[list[dict]] = None,
        ids: Optional[list[str]] = None,
    ) -> None:
        """
        Add documents to the vector store.

        Args:
            docs: List of document texts
            metadatas: Optional list of metadata dicts for each document
            ids: Optional list of document IDs (generated if not provided)
        """
        if not docs:
            logger.warning("No documents to add")
            return

        # Generate IDs if not provided
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in docs]

        # Ensure metadatas matches length
        if metadatas is None:
            metadatas = [{} for _ in docs]

        # Generate embeddings
        embeddings = await self.embeddings_manager.embed_batch(docs)

        # Add to ChromaDB (sync operation, run in thread pool)
        await asyncio.to_thread(
            self.collection.add,
            documents=docs,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )

        logger.info(f"Added {len(docs)} documents to vector store")

    async def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter: Optional[dict] = None,
    ) -> list[dict]:
        """
        Search for similar documents.

        Args:
            query: Query text
            k: Number of results to return
            filter: Optional metadata filter (e.g., {"user_id": "123"})

        Returns:
            List of result dicts with keys: content, score, metadata, id
        """
        # Generate query embedding
        query_embedding = await self.embeddings_manager.embed_text(query)

        # Query ChromaDB (sync operation, run in thread pool)
        results = await asyncio.to_thread(
            self.collection.query,
            query_embeddings=[query_embedding],
            n_results=k,
            where=filter,
            include=["documents", "metadatas", "distances"],
        )

        # Format results
        formatted_results = []
        if results and results["documents"] and len(results["documents"]) > 0:
            documents = results["documents"][0]
            metadatas = results["metadatas"][0] if results["metadatas"] else [{} for _ in documents]
            distances = results["distances"][0] if results["distances"] else [0.0 for _ in documents]
            ids = results["ids"][0] if results["ids"] else ["" for _ in documents]

            for doc, metadata, distance, doc_id in zip(documents, metadatas, distances, ids):
                # Convert distance to similarity score (1 - distance for cosine)
                score = 1.0 - distance

                formatted_results.append(
                    {
                        "content": doc,
                        "score": score,
                        "metadata": metadata,
                        "id": doc_id,
                    }
                )

        logger.debug(f"Similarity search returned {len(formatted_results)} results")
        return formatted_results

    async def delete_documents(self, ids: list[str]) -> None:
        """
        Delete documents by IDs.

        Args:
            ids: List of document IDs to delete
        """
        await asyncio.to_thread(self.collection.delete, ids=ids)
        logger.info(f"Deleted {len(ids)} documents from vector store")

    async def update_document(
        self,
        doc_id: str,
        document: str,
        metadata: Optional[dict] = None,
    ) -> None:
        """
        Update a document.

        Args:
            doc_id: Document ID
            document: New document text
            metadata: Optional new metadata
        """
        # Generate new embedding
        embedding = await self.embeddings_manager.embed_text(document)

        # Update in ChromaDB
        await asyncio.to_thread(
            self.collection.update,
            ids=[doc_id],
            documents=[document],
            embeddings=[embedding],
            metadatas=[metadata] if metadata else None,
        )

        logger.info(f"Updated document {doc_id}")

    async def get_document(self, doc_id: str) -> Optional[dict]:
        """
        Get a document by ID.

        Args:
            doc_id: Document ID

        Returns:
            Dict with content, metadata, id or None if not found
        """
        results = await asyncio.to_thread(
            self.collection.get, ids=[doc_id], include=["documents", "metadatas"]
        )

        if results and results["documents"] and len(results["documents"]) > 0:
            return {
                "content": results["documents"][0],
                "metadata": results["metadatas"][0] if results["metadatas"] else {},
                "id": doc_id,
            }

        return None

    async def count(self) -> int:
        """Get total number of documents in vector store."""
        return await asyncio.to_thread(self.collection.count)

    async def clear(self) -> None:
        """Delete all documents from the vector store."""
        # Get all IDs
        results = await asyncio.to_thread(self.collection.get, include=[])

        if results and results["ids"]:
            await self.delete_documents(results["ids"])

        logger.warning("Cleared all documents from vector store")

    async def index_session(self, session_key: str, session_store) -> None:
        """
        Index all messages from a session into the vector store.

        Args:
            session_key: Session identifier
            session_store: SessionStore instance to read messages from
        """
        # Get all messages
        messages = await session_store.get_messages(session_key, limit=1000)

        if not messages:
            logger.info(f"No messages to index for session {session_key}")
            return

        # Prepare documents
        docs = []
        metadatas = []
        ids = []

        for i, msg in enumerate(messages):
            docs.append(msg.content)
            metadatas.append(
                {
                    "session_key": session_key,
                    "role": msg.role,
                    "timestamp": msg.timestamp,
                }
            )
            ids.append(f"{session_key}_{i}")

        # Add to vector store
        await self.add_documents(docs, metadatas, ids)

        logger.info(f"Indexed {len(docs)} messages from session {session_key}")
