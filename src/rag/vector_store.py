"""Persistent ChromaDB storage for company policy documents."""

from pathlib import Path

import chromadb

from src.config import CHROMA_COLLECTION, CHROMA_PATH


def get_collection(
    storage_path: Path = CHROMA_PATH,
) -> chromadb.Collection:
    """Return the persistent company policies collection."""

    client = chromadb.PersistentClient(
        path=str(storage_path)
    )

    collection = client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        embedding_function=None,
        configuration={
            "hnsw": {
                "space": "cosine",
            }
        },
    )

    return collection