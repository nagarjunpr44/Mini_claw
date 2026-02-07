#!/usr/bin/env python3
"""
Seed knowledge base with example documents.

Useful for pre-populating the knowledge base with documentation,
FAQs, or other reference material.
"""

import asyncio
import logging
from pathlib import Path

from config.settings import get_settings
from core.memory.embeddings_manager import EmbeddingsManager
from core.memory.vector_store import VectorStore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def seed_knowledge(docs_dir: Path, collection_name: str = "miniclaw_knowledge"):
    """
    Seed knowledge base from documents directory.

    Args:
        docs_dir: Directory containing documents to index
        collection_name: ChromaDB collection name
    """
    settings = get_settings()

    # Initialize embeddings and vector store
    embeddings = EmbeddingsManager(
        api_key=settings.llm.openai_api_key,
        model=settings.llm.openai_embedding_model,
    )

    vector_store = VectorStore(
        persist_dir=settings.chromadb_dir,
        collection_name=collection_name,
        embeddings_manager=embeddings,
    )

    # Find all text/markdown files
    files = list(docs_dir.glob("**/*.txt")) + list(docs_dir.glob("**/*.md"))

    if not files:
        logger.warning(f"No documents found in {docs_dir}")
        return

    logger.info(f"Found {len(files)} documents to index")

    # Process each file
    for file_path in files:
        try:
            logger.info(f"Processing: {file_path.name}")

            content = file_path.read_text(encoding="utf-8")

            # Split into chunks (simple splitting by paragraphs)
            chunks = [chunk.strip() for chunk in content.split("\n\n") if chunk.strip()]

            # Add to vector store
            for i, chunk in enumerate(chunks):
                await vector_store.add_document(
                    document_id=f"{file_path.stem}_{i}",
                    text=chunk,
                    metadata={
                        "source": str(file_path),
                        "filename": file_path.name,
                        "chunk_index": i,
                    },
                )

            logger.info(f"  Indexed {len(chunks)} chunks")

        except Exception as e:
            logger.error(f"Failed to process {file_path}: {e}")

    logger.info("Knowledge seeding complete!")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Seed knowledge base")
    parser.add_argument(
        "docs_dir",
        type=Path,
        help="Directory containing documents to index",
    )
    parser.add_argument(
        "--collection",
        default="miniclaw_knowledge",
        help="ChromaDB collection name (default: miniclaw_knowledge)",
    )

    args = parser.parse_args()

    if not args.docs_dir.exists():
        print(f"Error: Directory not found: {args.docs_dir}")
        return

    asyncio.run(seed_knowledge(args.docs_dir, args.collection))


if __name__ == "__main__":
    main()
