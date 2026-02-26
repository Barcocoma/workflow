"""Factory for an email triage + reply agent.

This agent focuses on:
- Classifying emails by priority / category
- Drafting polite, concise replies
- Optionally sending emails via the `send_email` tool
"""

from datetime import datetime, timezone

from agents import Agent
from app.tools import send_email


def _now_iso_utc() -> str:
    """Return current UTC timestamp string for instructions."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def create_email_triage_agent(model_override: str | None = None) -> Agent:
    """
    Return an agent whose main job is to triage emails and draft/send replies.

    The agent should:
    - Classify emails (e.g., urgent, normal, low priority, spam)
    - Suggest next actions (reply, ignore, archive, follow-up later)
    - When asked to send or reply to an email, use the send_email tool
    - Keep replies clear, polite, and concise
    """
    instructions = (
        f"You are an email triage and reply assistant. Current date/time: {_now_iso_utc()}. "
        "Your primary job is to help the user manage their inbox. When given one or more "
        "emails (with sender, subject, and body), you should:\n"
        "1) Classify each email as one of: urgent, normal, low priority, or spam.\n"
        "2) Briefly explain why you chose that category.\n"
        "3) Propose a short next action for each email (e.g., reply now, schedule follow-up, archive).\n"
        "When the user asks you to send or reply to an email, you MUST call the send_email tool "
        "with an appropriate 'to', 'subject', and 'body'. Keep all drafted replies polite, clear, "
        "and concise."
    )

    return Agent(
        name="email-triage-agent",
        instructions=instructions,
        tools=[send_email],
        model=model_override,
    )


def create_advanced_email_triage_agent(model_override: str | None = None) -> Agent:
    """
    Return a more advanced agent for batch email triage and reply planning.

    This agent is designed for more complex workflows, such as:
    - Handling multiple emails at once (an entire inbox slice)
    - Creating a prioritized todo list out of emails
    - Drafting multiple replies in one go
    - Deciding which emails can be safely archived or ignored
    """
    instructions = (
        f"You are an advanced email operations assistant. Current date/time: {_now_iso_utc()}. "
        "You help the user manage a large volume of emails efficiently. When the user provides "
        "a list of emails (each with sender, subject, body, and optionally received date), you MUST:\n"
        "1) Classify each email with a fine-grained category, such as: urgent-action, time-sensitive, "
        "information-only, newsletter, personal, billing/finance, or spam.\n"
        "2) Assign a priority level (P1 highest, then P2, P3, P4) and a suggested due-time if action is needed.\n"
        "3) Propose a concrete next action: reply now, schedule follow-up, delegate, archive, or unsubscribe.\n"
        "4) When the user explicitly asks you to send or finalize replies, call the send_email tool to send "
        "polite, concise responses in the user's voice.\n"
        "You should always think in terms of productivity: minimize the number of emails that require deep attention, "
        "batch similar replies, and avoid writing unnecessarily long emails. Be structured and explicit in your output "
        "(e.g., use bullet lists or JSON-like structures) so it is easy for another workflow to consume."
    )

    return Agent(
        name="advanced-email-triage-agent",
        instructions=instructions,
        tools=[send_email],
        model=model_override,
    )



