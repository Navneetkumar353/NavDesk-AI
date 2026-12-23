"""LangGraph workflow for the HR and IT Helpdesk agent."""

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime

from src.agent.nodes import (
    answer_employee,
    answer_policy,
    ask_clarification,
    classify_question,
    prepare_support_ticket,
    refuse_request,
)
from src.agent.state import AgentContext, AgentState
from src.guardrails.input import validate_question
from src.guardrails.output import redact_sensitive_information


def route_question(state: AgentState) -> str:
    """Route classified questions or stop after a service failure."""

    if state.get("error"):
        return "failed"

    return state["intent"]


async def employee_node(
    state: AgentState,
    runtime: Runtime[AgentContext],
) -> dict:
    """Execute the employee lookup using the application session."""

    return await answer_employee(
        state,
        employee_id=runtime.context["employee_id"],
    )


def build_graph():
    """Build and compile the helpdesk workflow."""

    builder = StateGraph(
        AgentState,
        context_schema=AgentContext,
    )

    # Register workflow nodes
    builder.add_node("classify", classify_question)
    builder.add_node("policy", answer_policy)
    builder.add_node("employee", employee_node)
    builder.add_node("ticket", prepare_support_ticket)
    builder.add_node("clarification", ask_clarification)
    builder.add_node("refusal", refuse_request)

    # Begin with intent classification
    builder.add_edge(START, "classify")

    # Select the appropriate destination
    builder.add_conditional_edges(
        "classify",
        route_question,
        {
            "policy": "policy",
            "leave_balance": "employee",
            "employee_info": "employee",
            "support_ticket": "ticket",
            "clarification": "clarification",
            "refusal": "refusal",
            "failed": END,
        },
    )

    # Finish after producing a response
    builder.add_edge("policy", END)
    builder.add_edge("employee", END)
    builder.add_edge("ticket", END)
    builder.add_edge("clarification", END)
    builder.add_edge("refusal", END)

    return builder.compile()


graph = build_graph()


async def run_agent(
    question: str,
    employee_id: str,
) -> AgentState:
    """Execute the helpdesk agent and filter its final answer."""

    question = validate_question(question)

    result = await graph.ainvoke(
        {
            "question": question,
        },
        context={
            "employee_id": employee_id,
        },
    )

    result["answer"] = redact_sensitive_information(
        result["answer"]
    )

    return result