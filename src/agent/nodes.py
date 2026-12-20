"""Workflow nodes for the HR and IT Helpdesk agent."""

from src.agent.state import AgentState
from src.guardrails.input import classify_intent
from src.rag.generation import generate_policy_answer
from src.rag.retrieval import search_policy


def classify_question(state: AgentState) -> dict:
    """Identify the intent of the employee's question."""

    intent = classify_intent(state["question"])

    return {
        "intent": intent,
    }


def answer_policy(state: AgentState) -> dict:
    """Retrieve policy evidence and generate a grounded answer."""

    question = state["question"]

    chunks = search_policy(question)

    result = generate_policy_answer(question, chunks)

    return {
        "evidence": chunks,
        "answer": result["answer"],
        "sources": result["sources"],
    }