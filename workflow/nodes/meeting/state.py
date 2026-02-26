"""State definition for the meeting scheduling workflow."""

from typing import TypedDict, List, Dict, Any, Optional


class MeetingWorkflowState(TypedDict):
    """
    State object passed between meeting workflow nodes.

    - request: free-text meeting request from the user
    - participants: optional list of participant emails/names
    - candidate_dates: optional list of date strings to check (YYYY-MM-DD)
    - suggestions: optional structured suggestions / chosen slot
    - email_confirmation_result: text result from send_email (if any)
    - step: simple string status
    """

    request: str
    participants: Optional[List[str]]
    candidate_dates: Optional[List[str]]
    suggestions: Optional[Dict[str, Any]]
    email_confirmation_result: Optional[str]
    step: str



