"""Input node for the meeting workflow."""

from .state import MeetingWorkflowState


def input_node(state: MeetingWorkflowState) -> MeetingWorkflowState:
    """Mark that the meeting request has been received."""
    next_state = dict(state)
    next_state["step"] = "received"
    return next_state  # type: ignore[return-value]



