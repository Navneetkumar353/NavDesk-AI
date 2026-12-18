"""Tests for the RAG document ingestion pipeline."""

import pytest

from src.rag.ingest import load_documents


def test_load_documents():
    """Verify that all six policy documents are loaded."""

    documents = load_documents()

    assert len(documents) == 6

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