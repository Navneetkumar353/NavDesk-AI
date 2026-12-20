"""Tests for agent evaluation checks."""

from evaluate_agent import (
    check_answer,
    check_sources,
    load_questions,
)

from src.rag.generation import FALLBACK_ANSWER


def test_evaluation_dataset():
    """Verify that evaluation cases have unique IDs."""

    questions = load_questions()

    ids = [case["id"] for case in questions]

    assert questions
    assert len(ids) == len(set(ids))


def test_expected_answer_keywords():
    """Require all expected answer facts."""

    case = {
        "expected_abstention": False,
        "expected_keywords": [
            "8 days of annual leave",
            "6 days of sick leave",
        ],
    }

    correct_answer = (
        "You have 8 days of annual leave "
        "and 6 days of sick leave remaining."
    )

    incorrect_answer = (
        "You have 18 days of annual leave "
        "and 6 days of sick leave remaining."
    )

    assert check_answer(correct_answer, case)

    assert not check_answer(incorrect_answer, case)


def test_expected_abstention():
    """Require the supported fallback response."""

    case = {
        "expected_abstention": True,
        "expected_keywords": [],
    }

    assert check_answer(FALLBACK_ANSWER, case)

    assert not check_answer(
        "Employees receive a relocation allowance.",
        case,
    )


def test_expected_policy_source():
    """Verify expected citation matching."""

    source = {
        "source": "leave_policy.md",
        "section": "Annual Leave",
    }

    case = {
        "expected_source": source,
    }

    assert check_sources([source], case)

    assert not check_sources([], case)

    assert check_sources([], {"expected_source": None})

    assert not check_sources(
        [source],
        {"expected_source": None},
    )