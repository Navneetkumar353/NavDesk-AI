"""Tests for semantic policy retrieval."""

from unittest.mock import Mock

import pytest

from src.rag import retrieval
from src.rag.vector_store import get_collection


def test_empty_question():
    """Reject empty questions."""

    with pytest.raises(ValueError, match="Question cannot be empty"):
        retrieval.search_policy("   ")


def test_invalid_top_k():
    """Reject invalid retrieval counts."""

    with pytest.raises(ValueError, match="top_k"):
        retrieval.search_policy("Annual leave", top_k=0)


def test_empty_collection(tmp_path, monkeypatch):
    """Reject searches against an empty collection."""

    collection = get_collection(tmp_path / "chroma")

    monkeypatch.setattr(
        retrieval,
        "get_collection",
        lambda: collection,
    )

    with pytest.raises(RuntimeError, match="collection is empty"):
        retrieval.search_policy("Annual leave")


def test_semantic_retrieval(tmp_path, monkeypatch):
    """Verify that retrieval returns the closest document."""

    collection = get_collection(tmp_path / "chroma")

    collection.upsert(
        ids=["annual_leave", "password_reset"],
        documents=[
            "Employees receive 20 annual leave days.",
            "Reset your password through the company portal.",
        ],
        embeddings=[
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
        ],
        metadatas=[
            {
                "source": "leave_policy.md",
                "section": "Annual Leave",
                "category": "HR",
            },
            {
                "source": "password_policy.md",
                "section": "Password Reset",
                "category": "IT",
            },
        ],
    )

    monkeypatch.setattr(
        retrieval,
        "get_collection",
        lambda: collection,
    )

    mock_embeddings = Mock(
        return_value=[[1.0, 0.0, 0.0]]
    )

    monkeypatch.setattr(
        retrieval,
        "generate_embeddings",
        mock_embeddings,
    )

    results = retrieval.search_policy(
        "How many vacation days do I get?",
        top_k=5,
    )

    assert len(results) == 2

    assert results[0]["id"] == "annual_leave"

    assert results[0]["metadata"]["category"] == "HR"

    assert results[0]["similarity"] == pytest.approx(1.0)

    assert results[0]["distance"] == pytest.approx(0.0)

    mock_embeddings.assert_called_once_with(
        ["How many vacation days do I get?"]
    )