"""Context builder for RAG-enhanced code review."""

import logging
from typing import Any

from app.rag.vectorstore import VectorStore
from app.models.pr import PRInfo, PRDiff

logger = logging.getLogger(__name__)


class ContextBuilder:
    """Builds rich context for code review using RAG."""

    def __init__(self, vectorstore: VectorStore):
        self.vectorstore = vectorstore

    async def build_context(
        self, pr_info: PRInfo, diff: PRDiff
    ) -> dict[str, Any]:
        """Build comprehensive context for review.

        Args:
            pr_info: PR information.
            diff: Parsed diff information.

        Returns:
            Context dictionary with retrieved information.
        """
        context = {}

        # Get relevant code from the repository
        context["related_code"] = await self._find_related_code(diff)

        # Get relevant documentation
        context["documentation"] = await self._find_documentation(diff)

        # Get similar historical changes
        context["similar_changes"] = await self._find_similar_changes(diff)

        # Get coding standards
        context["standards"] = await self._find_standards(diff)

        return context

    async def _find_related_code(self, diff: PRDiff) -> list[dict[str, Any]]:
        """Find code related to the changes."""
        results = []
        for file in diff.files:
            if file.patch:
                docs = await self.vectorstore.search(
                    file.patch[:500], k=3
                )
                for doc in docs:
                    results.append({
                        "file": doc.metadata.get("file_path"),
                        "content": doc.page_content,
                        "relevance": "related_code",
                    })
        return results

    async def _find_documentation(self, diff: PRDiff) -> list[dict[str, Any]]:
        """Find relevant documentation."""
        # Search for docs related to changed files
        queries = [f.path for f in diff.files[:5]]  # Limit to first 5 files
        results = []
        for query in queries:
            docs = await self.vectorstore.search(
                query, k=2, filter_dict={"type": "documentation"}
            )
            for doc in docs:
                results.append({
                    "title": doc.metadata.get("title"),
                    "content": doc.page_content,
                    "source": doc.metadata.get("source"),
                })
        return results

    async def _find_similar_changes(self, diff: PRDiff) -> list[dict[str, Any]]:
        """Find similar historical changes."""
        # Combine diff content for search
        diff_text = "\n".join(f.patch for f in diff.files if f.patch)[:1000]
        docs = await self.vectorstore.search(
            diff_text, k=5, filter_dict={"type": "commit"}
        )
        return [
            {
                "commit": doc.metadata.get("commit_sha"),
                "message": doc.metadata.get("message"),
                "diff": doc.page_content,
            }
            for doc in docs
        ]

    async def _find_standards(self, diff: PRDiff) -> list[dict[str, Any]]:
        """Find relevant coding standards."""
        docs = await self.vectorstore.search(
            "coding standards conventions", k=3,
            filter_dict={"type": "standard"}
        )
        return [
            {
                "title": doc.metadata.get("title"),
                "content": doc.page_content,
            }
            for doc in docs
        ]
