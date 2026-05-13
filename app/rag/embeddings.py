"""Embedding model management."""

from langchain_community.embeddings import HuggingFaceEmbeddings

from app.config import settings


def get_embeddings() -> HuggingFaceEmbeddings:
    """Get embedding model instance.

    Returns:
        HuggingFaceEmbeddings instance configured with the model from settings.
    """
    return HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
