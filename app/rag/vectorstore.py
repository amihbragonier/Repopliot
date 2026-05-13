"""Vector store management with ChromaDB."""

import logging
from typing import Optional

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

from app.config import settings
from app.rag.embeddings import get_embeddings

logger = logging.getLogger(__name__)


class VectorStore:
    """Manages vector storage for code and documentation."""

    def __init__(self, collection_name: str = "repopilot"):
        self.collection_name = collection_name
        self.embeddings = get_embeddings()
        self._store: Optional[Chroma] = None

    @property
    def store(self) -> Chroma:
        """Lazy initialization of ChromaDB store."""
        if self._store is None:
            self._store = Chroma(
                collection_name=self.collection_name,
                embedding_function=self.embeddings,
                persist_directory=settings.vectorstore_path,
            )
        return self._store

    async def add_documents(self, documents: list[Document]) -> list[str]:
        """Add documents to the vector store.

        Args:
            documents: List of Document objects to add.

        Returns:
            List of document IDs.
        """
        ids = self.store.add_documents(documents)
        logger.info(f"Added {len(documents)} documents to {self.collection_name}")
        return ids

    async def search(
        self, query: str, k: int = None, filter_dict: dict = None
    ) -> list[Document]:
        """Search for similar documents.

        Args:
            query: Search query string.
            k: Number of results to return.
            filter_dict: Optional metadata filter.

        Returns:
            List of similar Document objects.
        """
        k = k or settings.retrieval_top_k
        results = self.store.similarity_search(
            query, k=k, filter=filter_dict
        )
        logger.info(f"Found {len(results)} documents for query")
        return results

    async def search_with_score(
        self, query: str, k: int = None
    ) -> list[tuple[Document, float]]:
        """Search with relevance scores.

        Args:
            query: Search query string.
            k: Number of results to return.

        Returns:
            List of (Document, score) tuples.
        """
        k = k or settings.retrieval_top_k
        return self.store.similarity_search_with_score(query, k=k)

    async def delete_collection(self) -> None:
        """Delete the entire collection."""
        self.store.delete_collection()
        self._store = None
        logger.info(f"Deleted collection {self.collection_name}")
