"""Load and prepare HR and IT policy documents for ingestion."""

import re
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


def chunk_documents(
    documents: list[dict[str, str]],
) -> list[dict]:
    """Split policy documents into sections with source metadata."""

    chunks = []
    seen_ids = set()

    for document in documents:
        source = document["source"]
        content = document["content"]

        # Separate the document header from its sections.
        parts = re.split(
            r"^##[ \t]+",
            content,
            flags=re.MULTILINE,
        )

        header = parts[0].strip()
        sections = parts[1:]

        if not sections:
            raise ValueError(
                f"No policy sections found in {source}"
            )

        if not header.startswith("# "):
            raise ValueError(
                f"Missing document title in {source}"
            )

        # Extract document-level metadata.
        title = header.splitlines()[0].removeprefix("# ").strip()

        if not title:
            raise ValueError(
                f"Empty document title in {source}"
            )

        if "**Department:** Human Resources" in header:
            category = "HR"
        elif "**Department:** Information Technology" in header:
            category = "IT"
        else:
            raise ValueError(
                f"Unknown department in {source}"
            )

        # Create one chunk for each Markdown section.
        for section in sections:
            heading, _, body = section.partition("\n")

            heading = heading.strip()
            body = body.strip()

            if not heading or not body:
                raise ValueError(
                    f"Empty section heading or content in {source}"
                )

            # Generate a stable chunk identifier.
            section_slug = re.sub(
                r"[^a-z0-9]+",
                "_",
                heading.lower(),
            ).strip("_")

            if not section_slug:
                raise ValueError(
                    f"Invalid section heading in {source}: {heading}"
                )

            chunk_id = f"{Path(source).stem}_{section_slug}"

            if chunk_id in seen_ids:
                raise ValueError(
                    f"Duplicate chunk ID: {chunk_id}"
                )

            seen_ids.add(chunk_id)

            chunks.append(
                {
                    "id": chunk_id,
                    "document": f"{title}\n{heading}\n\n{body}",
                    "metadata": {
                        "source": source,
                        "title": title,
                        "section": heading,
                        "category": category,
                    },
                }
            )

    return chunks