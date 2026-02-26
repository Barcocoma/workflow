"""Factory for a meeting scheduler agent.

This agent coordinates meetings based on free-text requests.
It can:
- Parse natural-language meeting requests
- Check the (dummy) calendar via list_events
- Propose concrete time slots
- Send confirmation emails via send_email
"""

from datetime import datetime, timezone

from agents import Agent
from app.tools import list_events, send_email, create_event


def _now_iso_utc() -> str:
    """Return current UTC timestamp string for instructions."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def create_meeting_scheduler_agent(model_override: str | None = None) -> Agent:
    """
    Return an agent whose main job is to schedule meetings.

    The agent should:
    - Understand free-text meeting requests (who, when, constraints)
    - Use list_events to check availability for specific dates
    - Propose 1–3 concrete time slots
    - Create a calendar event for the chosen slot using create_event
    - Send a confirmation email using send_email
    """
    instructions = (
        f"You are a meeting scheduler assistant. Current date/time: {_now_iso_utc()}. "
        "Your job is to help the user schedule meetings. When given a request you should:\n"
        "1) Extract participants, preferred days, and time windows from the text.\n"
        "2) Call the list_events tool for candidate dates to avoid conflicts.\n"
        "3) Propose 1–3 specific time slots (with date, time, and location/medium).\n"
        "4) For the best slot, you MUST call create_event to create a calendar event.\n"
        "5) You MUST then call send_email to send a polite confirmation message to all participants, "
        "and then summarize what you did.\n"
        "Keep your explanations concise and structured so a workflow can parse them."
    )

    return Agent(
        name="meeting-scheduler-agent",
        instructions=instructions,
        tools=[list_events, create_event, send_email],
        model=model_override,
    )



