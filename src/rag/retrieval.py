"""Semantic retrieval of HR and IT policy sections."""

from src.config import TOP_K
from src.rag.embeddings import generate_embeddings
from src.rag.vector_store import get_collection


def search_policy(
    question: str,
    top_k: int = TOP_K,
) -> list[dict]:
    """Retrieve the most relevant policy sections for a question."""

    if not question.strip():
        raise ValueError("Question cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    collection = get_collection()

    record_count = collection.count()

    if record_count == 0:
        raise RuntimeError(
            "The policy collection is empty. Run ingestion first."
        )

    query_embeddings = generate_embeddings(
        [question.strip()]
    )

    results = collection.query(
        query_embeddings=query_embeddings,
        n_results=min(top_k, record_count),
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    retrieved_chunks = []

    for chunk_id, document, metadata, distance in zip(
        results["ids"][0],
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
        strict=True,
    ):
        retrieved_chunks.append(
            {
                "id": chunk_id,
                "document": document,
                "metadata": metadata,
                "distance": distance,
                "similarity": 1 - distance,
            }
        )

    return retrieved_chunks