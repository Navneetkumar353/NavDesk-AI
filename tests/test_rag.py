"""Tests for the RAG document ingestion pipeline."""

import pytest

from src.rag.ingest import chunk_documents, load_documents


def test_load_documents():
    """Verify that all 24 policy documents are loaded."""

    documents = load_documents()

    assert len(documents) == 24

    for document in documents:
        assert document["source"].endswith(".md")
        assert document["content"].strip()


def test_missing_directory(tmp_path):
    """Verify that a missing directory raises an error."""

    missing_directory = tmp_path / "missing"

    with pytest.raises(FileNotFoundError):
        load_documents(missing_directory)


def test_empty_directory(tmp_path):
    """Verify that an empty directory raises an error."""

    with pytest.raises(ValueError, match="No Markdown documents"):
        load_documents(tmp_path)


def test_empty_document(tmp_path):
    """Verify that an empty Markdown file raises an error."""

    empty_file = tmp_path / "empty.md"

    empty_file.write_text("   \n", encoding="utf-8")

    with pytest.raises(ValueError, match="document is empty"):
        load_documents(tmp_path)


def test_ignore_non_markdown_files(tmp_path):
    """Verify that unsupported file types are ignored."""

    (tmp_path / "policy.md").write_text(
        "# Test Policy\n\nExample content.",
        encoding="utf-8",
    )

    (tmp_path / "example.txt").write_text(
        "This file should be ignored.",
        encoding="utf-8",
    )

    documents = load_documents(tmp_path)

    assert documents == [
        {
            "source": "policy.md",
            "content": "# Test Policy\n\nExample content.",
        }
    ]


def test_chunk_count():
    """Verify that the policy dataset produces 206 chunks."""

    documents = load_documents()
    chunks = chunk_documents(documents)

    assert len(chunks) == 206


def test_chunk_ids_are_unique():
    """Verify that each chunk has a unique identifier."""

    chunks = chunk_documents(load_documents())

    chunk_ids = [chunk["id"] for chunk in chunks]

    assert len(chunk_ids) == len(set(chunk_ids))


def test_chunk_metadata():
    """Verify that each chunk contains valid source metadata."""

    chunks = chunk_documents(load_documents())

    for chunk in chunks:
        assert chunk["id"]
        assert chunk["document"].strip()

        metadata = chunk["metadata"]

        assert metadata["source"].endswith(".md")
        assert metadata["title"]
        assert metadata["section"]
        assert metadata["category"] in {"HR", "IT"}


def test_annual_leave_chunk():
    """Verify the content and metadata of the annual leave section."""

    chunks = chunk_documents(load_documents())

    annual_leave = next(
        chunk for chunk in chunks
        if chunk["id"] == "leave_policy_annual_leave"
    )

    assert "20 working days" in annual_leave["document"]

    assert annual_leave["metadata"] == {
        "source": "leave_policy.md",
        "title": "Leave Policy",
        "section": "Annual Leave",
        "category": "HR",
    }


def test_chunk_ids_are_stable():
    """Verify that repeated chunking produces identical IDs."""

    documents = load_documents()

    first_chunks = chunk_documents(documents)
    second_chunks = chunk_documents(documents)

    first_ids = [chunk["id"] for chunk in first_chunks]
    second_ids = [chunk["id"] for chunk in second_chunks]

    assert first_ids == second_ids


def test_document_without_sections():
    """Verify that documents without section headings are rejected."""

    documents = [
        {
            "source": "invalid.md",
            "content": "# Invalid Policy\n\nNo sections available.",
        }
    ]

    with pytest.raises(ValueError, match="No policy sections"):
        chunk_documents(documents)


def test_duplicate_section_ids():
    """Verify that duplicate section identifiers are rejected."""

    documents = [
        {
            "source": "test_policy.md",
            "content": (
                "# Test Policy\n\n"
                "**Department:** Human Resources\n\n"
                "## Annual Leave\n\n"
                "First section.\n\n"
                "## Annual Leave\n\n"
                "Second section."
            ),
        }
    ]

    with pytest.raises(ValueError, match="Duplicate chunk ID"):
        chunk_documents(documents)