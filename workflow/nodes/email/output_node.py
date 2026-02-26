"""Output node for the email workflow.

Finalizes the state after triage.
"""

from .state import EmailWorkflowState


def output_node(state: EmailWorkflowState) -> EmailWorkflowState:
    """Mark the workflow as completed."""
    next_state = dict(state)
    # If triage hasn't set a step yet, ensure we have a completion marker.
    if next_state.get("step") != "triaged":
        next_state["step"] = "completed"
    else:
        next_state["step"] = "completed"
    return next_state  # type: ignore[return-value]



