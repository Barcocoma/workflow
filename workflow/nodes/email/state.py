"""State definition for the email triage workflow."""

from typing import TypedDict, List, Dict, Any, Optional


class EmailWorkflowState(TypedDict):
    """
    State object passed between email workflow nodes.

    - emails: list of email dicts (sender, subject, body, received_at?)
    - triage_summary: text summary of what was done
    - step: simple string status
    """

    emails: List[Dict[str, Any]]
    triage_summary: Optional[str]
    step: str


