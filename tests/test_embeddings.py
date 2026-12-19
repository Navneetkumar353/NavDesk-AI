"""Unit tests for embedding generation."""

from unittest.mock import Mock

import pytest

from src.rag import embeddings


def test_empty_embedding_input():
    """Reject an empty input list."""

    with pytest.raises(ValueError, match="No texts provided"):
        embeddings.generate_embeddings([])


def test_blank_embedding_input():
    """Reject whitespace-only text."""

    with pytest.raises(ValueError, match="empty text"):
        embeddings.generate_embeddings(["Annual leave", "   "])


def test_missing_api_key(monkeypatch):
    """Reject embedding requests without an API key."""

    monkeypatch.setattr(embeddings, "OPENAI_API_KEY", None)

    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        embeddings.generate_embeddings(["Annual leave"])


def test_missing_embedding_model(monkeypatch):
    """Reject embedding requests without a configured model."""

    monkeypatch.setattr(embeddings, "OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(embeddings, "OPENAI_EMBEDDING_MODEL", None)

    with pytest.raises(ValueError, match="OPENAI_EMBEDDING_MODEL"):
        embeddings.generate_embeddings(["Annual leave"])


def test_generate_embeddings(monkeypatch):
    """Verify embedding generation using a simulated API response."""

    monkeypatch.setattr(embeddings, "OPENAI_API_KEY", "test-key")

    monkeypatch.setattr(
        embeddings,
        "OPENAI_EMBEDDING_MODEL",
        "test-model",
    )

    mock_client = Mock()

    mock_client.embeddings.create.return_value.data = [
        Mock(index=1, embedding=[0.4, 0.5, 0.6]),
        Mock(index=0, embedding=[0.1, 0.2, 0.3]),
    ]

    mock_openai = Mock(return_value=mock_client)

    monkeypatch.setattr(embeddings, "OpenAI", mock_openai)

    texts = ["Annual leave", "Password reset"]

    result = embeddings.generate_embeddings(texts)

    assert result == [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]

    mock_client.embeddings.create.assert_called_once_with(
        model="test-model",
        input=texts,
    )