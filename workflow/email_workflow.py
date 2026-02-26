"""
Email Triage + Send Workflow (LangGraph)

This workflow demonstrates:
- Passing a batch of emails through LangGraph
- Using an agent node to triage and send replies
- Returning a structured summary of what happened

Structure (linear):
START → input → triage → output → END
"""

from langgraph.graph import StateGraph, END

from workflow.nodes.email import (
    EmailWorkflowState,
    input_node,
    triage_node,
    output_node,
)


def create_email_workflow() -> StateGraph:
    """Create a simple email triage + send workflow."""
    workflow = StateGraph(EmailWorkflowState)

    workflow.add_node("input", input_node)
    workflow.add_node("triage", triage_node)
    workflow.add_node("output", output_node)

    workflow.set_entry_point("input")
    workflow.add_edge("input", "triage")
    workflow.add_edge("triage", "output")
    workflow.add_edge("output", END)

    return workflow


def run_email_workflow(emails: list[dict]) -> EmailWorkflowState:
    """Execute the email workflow for a batch of emails."""
    # Create and compile the workflow
    workflow = create_email_workflow()
    app = workflow.compile()

    initial_state: EmailWorkflowState = {
        "emails": emails,
        "triage_summary": None,
        "step": "started",
    }

    final_state = app.invoke(initial_state)
    return final_state



