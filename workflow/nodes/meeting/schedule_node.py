"""Scheduling node for the meeting workflow.

Uses the meeting scheduler agent to:
- Understand the request
- Check calendar availability via list_events
- Propose time slots
- Optionally send a confirmation email
"""

import json
import os
from typing import Any, Dict

from openai import OpenAI

from agents import execute_tool_by_name, get_tool_specs
from app.agents import create_meeting_scheduler_agent
from .state import MeetingWorkflowState


def _get_openai_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    return OpenAI(api_key=api_key)


def schedule_node(state: MeetingWorkflowState) -> MeetingWorkflowState:
    """Run the meeting scheduler agent over the request."""
    client = _get_openai_client()
    agent = create_meeting_scheduler_agent()

    request_text = state["request"]
    participants = state.get("participants") or []
    candidate_dates = state.get("candidate_dates") or []

    payload: Dict[str, Any] = {
        "request": request_text,
        "participants": participants,
        "candidate_dates": candidate_dates,
    }

    messages = [
        {"role": "system", "content": agent.instructions},
        {
            "role": "user",
            "content": (
                "Here is a meeting scheduling request in JSON format. "
                "You MUST do all of the following steps automatically (no further user confirmation): "
                "1) Check availability using list_events for any relevant dates. "
                "2) Propose 1–3 concrete time slots and choose the BEST one. "
                "3) Call create_event to create a calendar event for the chosen slot. "
                "4) Call send_email to send a confirmation email for the chosen slot to ALL participants. "
                "5) Return a short JSON summary of the chosen slot, the created event, and what you sent by email.\n\n"
                + json.dumps(payload, ensure_ascii=False)
            ),
        },
    ]

    tools = get_tool_specs(agent.tools)
    model = agent.model or "gpt-4o-mini"

    suggestions: Dict[str, Any] = {}
    email_result_text = ""

    # First call, let the agent decide whether to call tools
    first = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )
    first_message = first.choices[0].message
    if first_message.content:
        # Try to parse a JSON-like suggestions object; fall back to raw text.
        try:
            suggestions = json.loads(first_message.content)
        except Exception:
            suggestions = {"raw": first_message.content}

    messages.append(
        {
            "role": "assistant",
            "content": first_message.content or "",
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in (first_message.tool_calls or [])
            ],
        }
    )

    # Execute any tools requested (list_events, send_email)
    if first_message.tool_calls:
        for call in first_message.tool_calls:
            args = json.loads(call.function.arguments or "{}")
            result = execute_tool_by_name(agent.tools, call.function.name, args)
            # Capture any send_email results explicitly
            if call.function.name == "send_email":
                email_result_text = str(result)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": str(result),
                }
            )

        # Follow-up to refine suggestions if needed
        follow_up = client.chat.completions.create(
            model=model,
            messages=messages,
        )
        follow_content = follow_up.choices[0].message.content
        if follow_content:
            try:
                suggestions = json.loads(follow_content)
            except Exception:
                suggestions = {"raw": follow_content}

    # Failsafe: if no send_email/create_event tool call happened, do both ourselves.
    if not email_result_text and participants:
        # Use the first candidate date (if any) for a basic confirmation + event.
        date_str = candidate_dates[0] if candidate_dates else "the requested date"

        # 1) Create a simple calendar event at a default time window.
        try:
            event_result = execute_tool_by_name(
                agent.tools,
                "create_event",
                {
                    "summary": "30-minute meeting (auto-scheduled)",
                    "date": date_str,
                    "start_time": "14:00",
                    "end_time": "14:30",
                    "description": f"Auto-scheduled meeting.\n\nOriginal request:\n{request_text}",
                    "location": "Zoom",
                    "time_zone": None,
                },
            )
        except Exception as exc:  # pragma: no cover - defensive
            event_result = f"Failed to create event: {exc}"

        # 2) Send confirmation emails to all participants.
        subject = f"Meeting confirmation for {date_str}"
        body = (
            f"Hello,\n\n"
            f"This is an automatic confirmation for a 30-minute meeting on {date_str}.\n\n"
            f"Original request:\n{request_text}\n\n"
            f"Calendar status: {event_result}\n\n"
            f"Thank you."
        )
        results = []
        for p in participants:
            res = execute_tool_by_name(
                agent.tools,
                "send_email",
                {"to": p, "subject": subject, "body": body},
            )
            results.append(str(res))
        email_result_text = f"{event_result} | " + " | ".join(results)

    next_state: MeetingWorkflowState = dict(state)
    next_state["suggestions"] = suggestions
    next_state["email_confirmation_result"] = (
        email_result_text or next_state.get("email_confirmation_result")
    )
    next_state["step"] = "scheduled"
    return next_state  # type: ignore[return-value]



