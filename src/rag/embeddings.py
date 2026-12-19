"""Generate text embeddings using the OpenAI API."""

from openai import OpenAI

from src.config import OPENAI_API_KEY, OPENAI_EMBEDDING_MODEL


def generate_embeddings(
    texts: list[str],
) -> list[list[float]]:
    """Generate one embedding vector for each input text."""

    if not texts:
        raise ValueError("No texts provided for embedding generation.")

    if any(not text.strip() for text in texts):
        raise ValueError("Embedding inputs cannot contain empty text.")

    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is not configured.")

    if not OPENAI_EMBEDDING_MODEL:
        raise ValueError("OPENAI_EMBEDDING_MODEL is not configured.")

    client = OpenAI(api_key=OPENAI_API_KEY)

    response = client.embeddings.create(
        model=OPENAI_EMBEDDING_MODEL,
        input=texts,
    )

    embeddings = [
        item.embedding
        for item in sorted(
            response.data,
            key=lambda item: item.index,
        )
    ]

    if len(embeddings) != len(texts):
        raise ValueError(
            "Embedding count does not match input text count."
        )

    return embeddings
