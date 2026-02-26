"""Input node for the email workflow.

Simply accepts the incoming list of emails and marks the step.
"""

from .state import EmailWorkflowState


def input_node(state: EmailWorkflowState) -> EmailWorkflowState:
    """Initialize the email workflow state."""
    next_state = dict(state)
    next_state["step"] = "received"
    return next_state  # type: ignore[return-value]



