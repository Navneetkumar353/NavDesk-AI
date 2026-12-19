"""Tests for grounded policy answer generation."""

from unittest.mock import Mock

import pytest

from src.rag import generation


@pytest.fixture
def sample_chunks():
    """Provide a controlled policy section for testing."""

    return [
        {
            "id": "leave_policy_annual_leave",
            "document": (
                "Leave Policy\nAnnual Leave\n\n"
                "Employees receive 20 annual leave days."
            ),
            "metadata": {
                "source": "leave_policy.md",
                "section": "Annual Leave",
                "category": "HR",
            },
        }
    ]


@pytest.fixture
def mock_client(monkeypatch):
    """Replace the OpenAI client with a simulated client."""

    client = Mock()

    monkeypatch.setattr(
        generation,
        "OPENAI_API_KEY",
        "test-key",
    )

    monkeypatch.setattr(
        generation,
        "OPENAI_MODEL",
        "test-model",
    )

    monkeypatch.setattr(
        generation,
        "OpenAI",
        Mock(return_value=client),
    )

    return client


def test_empty_question():
    """Reject empty questions."""

    with pytest.raises(ValueError, match="Question cannot be empty"):
        generation.generate_policy_answer("   ", [])


def test_empty_context(mock_client):
    """Return a fallback without calling the model."""

    result = generation.generate_policy_answer(
        "What is the relocation allowance?",
        [],
    )

    assert result["answer"] == generation.FALLBACK_ANSWER
    assert result["sources"] == []

    mock_client.responses.parse.assert_not_called()


def test_grounded_answer(sample_chunks, mock_client):
    """Verify that valid source IDs map to actual metadata."""

    mock_client.responses.parse.return_value.output_parsed = (
        generation.PolicyAnswer(
            answer="Employees receive 20 annual leave days.",
            source_ids=[1],
        )
    )

    result = generation.generate_policy_answer(
        "How many annual leave days do I get?",
        sample_chunks,
    )

    assert "20" in result["answer"]

    assert result["sources"] == [
        {
            "source": "leave_policy.md",
            "section": "Annual Leave",
        }
    ]

    mock_client.responses.parse.assert_called_once()


def test_insufficient_evidence(sample_chunks, mock_client):
    """Return a fallback when the model finds insufficient evidence."""

    mock_client.responses.parse.return_value.output_parsed = (
        generation.PolicyAnswer(
            answer="",
            source_ids=[],
        )
    )

    result = generation.generate_policy_answer(
        "What is the relocation allowance?",
        sample_chunks,
    )

    assert result["answer"] == generation.FALLBACK_ANSWER
    assert result["sources"] == []


@pytest.mark.parametrize("invalid_id", [0, -1, 5])
def test_invalid_citation(
    sample_chunks,
    mock_client,
    invalid_id,
):
    """Reject references to sources that do not exist."""

    mock_client.responses.parse.return_value.output_parsed = (
        generation.PolicyAnswer(
            answer="An unsupported answer.",
            source_ids=[invalid_id],
        )
    )

    result = generation.generate_policy_answer(
        "What is the leave policy?",
        sample_chunks,
    )

    assert result["answer"] == generation.FALLBACK_ANSWER
    assert result["sources"] == []


def test_duplicate_citations(sample_chunks, mock_client):
    """Remove repeated source references."""

    mock_client.responses.parse.return_value.output_parsed = (
        generation.PolicyAnswer(
            answer="Employees receive 20 annual leave days.",
            source_ids=[1, 1],
        )
    )

    result = generation.generate_policy_answer(
        "What is the leave policy?",
        sample_chunks,
    )

    assert len(result["sources"]) == 1


def test_missing_model_response(sample_chunks, mock_client):
    """Handle a missing parsed model response."""

    mock_client.responses.parse.return_value.output_parsed = None

    with pytest.raises(RuntimeError, match="usable policy response"):
        generation.generate_policy_answer(
            "What is the leave policy?",
            sample_chunks,
        )
        