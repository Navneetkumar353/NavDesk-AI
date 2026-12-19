"""Tests for persistent vector storage and incremental ingestion."""

from unittest.mock import Mock

import pytest

from src.rag import ingest
from src.rag.vector_store import get_collection


@pytest.fixture
def test_collection(tmp_path):
    """Create an isolated ChromaDB collection."""

    return get_collection(tmp_path / "chroma")


def test_collection_creation(test_collection):
    """Verify that a new collection is empty."""

    assert test_collection.name == "company_policies"
    assert test_collection.count() == 0


def test_store_and_retrieve(test_collection):
    """Verify document storage and retrieval."""

    test_collection.upsert(
        ids=["test_chunk"],
        documents=["Annual leave policy"],
        embeddings=[[0.1, 0.2, 0.3]],
        metadatas=[{"category": "HR"}],
    )

    result = test_collection.get(
        ids=["test_chunk"],
        include=["documents", "metadatas"],
    )

    assert test_collection.count() == 1
    assert result["documents"] == ["Annual leave policy"]
    assert result["metadatas"][0]["category"] == "HR"


def test_upsert_prevents_duplicates(test_collection):
    """Verify that repeated insertion updates an existing record."""

    for text in ["Original policy", "Updated policy"]:
        test_collection.upsert(
            ids=["test_chunk"],
            documents=[text],
            embeddings=[[0.1, 0.2, 0.3]],
        )

    result = test_collection.get(
        ids=["test_chunk"],
        include=["documents"],
    )

    assert test_collection.count() == 1
    assert result["documents"] == ["Updated policy"]


def test_incremental_ingestion(test_collection, monkeypatch):
    """Verify that unchanged documents are not embedded twice."""

    monkeypatch.setattr(
        ingest,
        "get_collection",
        lambda: test_collection,
    )

    monkeypatch.setattr(
        ingest,
        "OPENAI_EMBEDDING_MODEL",
        "test-model",
    )

    mock_embeddings = Mock(
        side_effect=lambda texts: [
            [0.1, 0.2, 0.3] for _ in texts
        ]
    )

    monkeypatch.setattr(
        ingest,
        "generate_embeddings",
        mock_embeddings,
    )

    first_result = ingest.ingest_documents()
    second_result = ingest.ingest_documents()

    assert first_result["embedded"] == first_result["chunks"]
    assert first_result["stored"] > 0

    assert second_result["embedded"] == 0
    assert second_result["unchanged"] == first_result["chunks"]
    assert second_result["stored"] == first_result["stored"]

    assert mock_embeddings.call_count == 1