"""
Meeting Scheduling Workflow (LangGraph)

Flow:
START → input → schedule → END

This workflow:
- Accepts a free-text meeting request (+ optional participants, dates)
- Uses the meeting scheduler agent to propose slots
- Optionally sends a confirmation email via send_email
- Returns structured suggestions and any email confirmation result
"""

from langgraph.graph import StateGraph, END

from workflow.nodes.meeting import (
    MeetingWorkflowState,
    input_node,
    schedule_node,
)


def create_meeting_workflow() -> StateGraph:
    """Create the meeting scheduling workflow."""
    workflow = StateGraph(MeetingWorkflowState)

    workflow.add_node("input", input_node)
    workflow.add_node("schedule", schedule_node)

    workflow.set_entry_point("input")
    workflow.add_edge("input", "schedule")
    workflow.add_edge("schedule", END)

    return workflow


def run_meeting_workflow(
    request: str,
    participants: list[str] | None = None,
    candidate_dates: list[str] | None = None,
) -> MeetingWorkflowState:
    """Execute the meeting scheduling workflow."""
    workflow = create_meeting_workflow()
    app = workflow.compile()

    initial_state: MeetingWorkflowState = {
        "request": request,
        "participants": participants or [],
        "candidate_dates": candidate_dates or [],
        "suggestions": None,
        "email_confirmation_result": None,
        "step": "started",
    }

    final_state = app.invoke(initial_state)
    return final_state



