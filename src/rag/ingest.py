"""Load and prepare HR and IT policy documents for ingestion."""

from pathlib import Path

from src.config import POLICIES_DIR


def load_documents(
    directory: Path = POLICIES_DIR,
) -> list[dict[str, str]]:
    """Load Markdown policy documents from the specified directory."""

    if not directory.is_dir():
        raise FileNotFoundError(
            f"Policy directory not found: {directory}"
        )

    documents = []

    for file_path in sorted(directory.glob("*.md")):
        if not file_path.is_file():
            continue

        content = file_path.read_text(
            encoding="utf-8-sig"
        ).strip()

        if not content:
            raise ValueError(
                f"Policy document is empty: {file_path.name}"
            )

        documents.append(
            {
                "source": file_path.name,
                "content": content,
            }
        )

    if not documents:
        raise ValueError(
            f"No Markdown documents found in: {directory}"
        )

    return documents