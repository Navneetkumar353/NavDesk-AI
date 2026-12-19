"""Evaluate policy retrieval and grounded answer generation."""

import json

from src.config import DATA_DIR
from src.rag.generation import FALLBACK_ANSWER, generate_policy_answer
from src.rag.retrieval import search_policy


def evaluate_rag() -> None:
    """Evaluate the RAG pipeline against predefined questions."""

    evaluation_file = DATA_DIR / "evaluation" / "rag_questions.json"

    questions = json.loads(
        evaluation_file.read_text(encoding="utf-8-sig")
    )

    answerable_count = 0
    unanswerable_count = 0

    top_1_hits = 0
    top_3_hits = 0
    reciprocal_rank_sum = 0.0

    expected_citation_hits = 0
    correct_abstentions = 0

    for item in questions:
        question = item["question"]

        # Retrieve once and reuse the evidence for generation.
        chunks = search_policy(question, top_k=3)

        result = generate_policy_answer(question, chunks)

        print("\n" + "=" * 70)
        print(f"ID: {item['id']}")
        print(f"Question: {question}")

        print("\nRetrieved sections:")

        for rank, chunk in enumerate(chunks, start=1):
            metadata = chunk["metadata"]

            print(
                f"{rank}. {metadata['section']} "
                f"(Similarity: {chunk['similarity']:.4f})"
            )

        print(f"\nExpected: {item['expected_answer']}")
        print(f"Actual: {result['answer']}")

        print("\nCitations:")

        for source in result["sources"]:
            print(
                f"- {source['source']} - {source['section']}"
            )

        if item["answerable"]:
            answerable_count += 1

            expected = (
                item["expected_source"],
                item["expected_section"],
            )

            retrieved = [
                (
                    chunk["metadata"]["source"],
                    chunk["metadata"]["section"],
                )
                for chunk in chunks
            ]

            citations = [
                (source["source"], source["section"])
                for source in result["sources"]
            ]

            if expected in retrieved:
                rank = retrieved.index(expected) + 1

                top_3_hits += 1
                reciprocal_rank_sum += 1 / rank

                if rank == 1:
                    top_1_hits += 1

            if expected in citations:
                expected_citation_hits += 1

        else:
            unanswerable_count += 1

            if (
                result["answer"] == FALLBACK_ANSWER
                and not result["sources"]
            ):
                correct_abstentions += 1

    print("\n" + "=" * 70)
    print("RAG EVALUATION SUMMARY")
    print("=" * 70)

    print(f"Total questions: {len(questions)}")
    print(f"Answerable questions: {answerable_count}")
    print(f"Unanswerable questions: {unanswerable_count}")

    if answerable_count:
        print(f"Hit Rate@1: {top_1_hits / answerable_count:.2%}")
        print(f"Hit Rate@3: {top_3_hits / answerable_count:.2%}")

        print(
            f"MRR@3: "
            f"{reciprocal_rank_sum / answerable_count:.4f}"
        )

        print(
            f"Expected citation hit rate: "
            f"{expected_citation_hits / answerable_count:.2%}"
        )

    if unanswerable_count:
        print(
            f"Correct abstentions: "
            f"{correct_abstentions}/{unanswerable_count}"
        )


if __name__ == "__main__":
    evaluate_rag()