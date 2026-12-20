"""Evaluate the HR and IT Helpdesk agent end to end."""

import asyncio
import json
import re
from statistics import mean
from time import perf_counter

from src.agent.graph import run_agent
from src.config import DATA_DIR
from src.rag.generation import FALLBACK_ANSWER


EVALUATION_FILE = DATA_DIR / "evaluation" / "agent_questions.json"


def load_questions() -> list[dict]:
    """Load the agent evaluation dataset."""

    with EVALUATION_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def check_answer(answer: str, case: dict) -> bool:
    """Check for expected answer facts or the fallback response."""

    if case["expected_abstention"]:
        return answer.strip() == FALLBACK_ANSWER

    if not answer.strip():
        return False

    normalized_answer = answer.casefold()

    return all(
        re.search(
            rf"(?<!\w){re.escape(keyword.casefold())}(?!\w)",
            normalized_answer,
        )
        for keyword in case["expected_keywords"]
    )


def check_sources(sources: list[dict], case: dict) -> bool:
    """Check that the expected citation behavior is present."""

    expected_source = case["expected_source"]

    if expected_source is None:
        return not sources

    return expected_source in sources


async def evaluate_agent():
    """Execute evaluation questions and report agent performance."""

    questions = load_questions()

    if not questions:
        raise ValueError("The evaluation dataset is empty.")

    correct_routes = 0
    correct_answers = 0
    correct_citations = 0
    correct_abstentions = 0
    complete_passes = 0
    execution_failures = 0

    latencies = []

    abstention_cases = sum(
        case["expected_abstention"]
        for case in questions
    )

    for case in questions:

        print("=" * 75)
        print("ID:", case["id"])
        print("Employee:", case["employee_id"])
        print("Question:", case["question"])

        start = perf_counter()

        try:
            result = await run_agent(
                question=case["question"],
                employee_id=case["employee_id"],
            )

        except Exception as error:
            elapsed = perf_counter() - start

            execution_failures += 1

            print("Execution failed:", type(error).__name__)
            print(f"Latency: {elapsed:.2f} seconds")
            print("Overall: FAIL")

            continue

        elapsed = perf_counter() - start

        if result.get("error"):

            execution_failures += 1

            print("Service failure:", result["error"])
            print("Answer:", result["answer"])
            print(f"Latency: {elapsed:.2f} seconds")
            print("Overall: FAIL")

            continue

        latencies.append(elapsed)

        answer = result["answer"]
        sources = result.get("sources", [])

        route_correct = (
            result["intent"] == case["expected_intent"]
        )

        answer_correct = check_answer(answer, case)

        citation_correct = check_sources(sources, case)

        if route_correct:
            correct_routes += 1

        if answer_correct:
            correct_answers += 1

        if citation_correct:
            correct_citations += 1

        if (
            case["expected_abstention"]
            and answer_correct
            and citation_correct
        ):
            correct_abstentions += 1

        passed = (
            route_correct
            and answer_correct
            and citation_correct
        )

        if passed:
            complete_passes += 1

        print("Expected intent:", case["expected_intent"])
        print("Predicted intent:", result["intent"])

        print("\nAnswer:")
        print(answer)

        print("\nSources:")

        if sources:

            for source in sources:

                print(
                    f"- {source['source']} "
                    f"- {source['section']}"
                )

        else:
            print("None")

        print("\nEvaluation:")

        print("Routing:", "PASS" if route_correct else "FAIL")

        print(
            "Answer checks:",
            "PASS" if answer_correct else "FAIL",
        )

        print(
            "Citation checks:",
            "PASS" if citation_correct else "FAIL",
        )

        print(f"Latency: {elapsed:.2f} seconds")

        print("Overall:", "PASS" if passed else "FAIL")

    total = len(questions)

    print("=" * 75)
    print("AGENT EVALUATION SUMMARY")
    print("=" * 75)

    print("Total questions:", total)
    print("Execution failures:", execution_failures)

    print(
        f"Routing accuracy: "
        f"{correct_routes / total:.2%}"
    )

    print(
        f"Answer check pass rate: "
        f"{correct_answers / total:.2%}"
    )

    print(
        f"Citation check pass rate: "
        f"{correct_citations / total:.2%}"
    )

    print(
        f"Correct abstentions: "
        f"{correct_abstentions}/{abstention_cases}"
    )

    print(
        f"Overall pass rate: "
        f"{complete_passes / total:.2%}"
    )

    if latencies:

        print(
            f"Average latency: "
            f"{mean(latencies):.2f} seconds"
        )

        print(
            f"Minimum latency: "
            f"{min(latencies):.2f} seconds"
        )

        print(
            f"Maximum latency: "
            f"{max(latencies):.2f} seconds"
        )


if __name__ == "__main__":
    asyncio.run(evaluate_agent())