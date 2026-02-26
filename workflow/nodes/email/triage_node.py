"""Triage + send node for the email workflow.

This node:
- Uses the advanced email triage agent to analyze a batch of emails
- Lets the agent call the `send_email` tool to actually send replies
- Stores a textual summary of what happened in `triage_summary`
"""

import json
import os

from openai import OpenAI

from agents import execute_tool_by_name, get_tool_specs
from app.agents import create_advanced_email_triage_agent
from .state import EmailWorkflowState


def _get_openai_client() -> OpenAI:
    """Return an OpenAI client using the same pattern as the FastAPI app."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    return OpenAI(api_key=api_key)


def triage_node(state: EmailWorkflowState) -> EmailWorkflowState:
    """Run advanced triage and optionally send replies via the agent."""
    client = _get_openai_client()
    agent = create_advanced_email_triage_agent()

    emails_payload = state["emails"]

    messages = [
        {"role": "system", "content": agent.instructions},
        {
            "role": "user",
            "content": (
                "Here is a batch of emails in JSON format. "
                "For any email where a reply is appropriate, you should both: "
                "1) classify and prioritize it, and 2) actually send the reply "
                "using the send_email tool.\n\n"
                + json.dumps({"emails": emails_payload}, ensure_ascii=False)
            ),
        },
    ]
    tools = get_tool_specs(agent.tools)
    model = agent.model or "gpt-4o-mini"

    triage_text_parts: list[str] = []

    # First call – let the model decide whether to call tools.
    first = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )
    first_message = first.choices[0].message
    if first_message.content:
        triage_text_parts.append(first_message.content)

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

    # If the agent requested any tools (e.g., send_email), execute them.
    if first_message.tool_calls:
        for call in first_message.tool_calls:
            args = json.loads(call.function.arguments or "{}")
            result = execute_tool_by_name(agent.tools, call.function.name, args)
            triage_text_parts.append(str(result))
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": str(result),
                }
            )

        # Follow-up call so the model can summarize what it did.
        follow_up = client.chat.completions.create(
            model=model,
            messages=messages,
        )
        follow_content = follow_up.choices[0].message.content
        if follow_content:
            triage_text_parts.append(follow_content)

    next_state = dict(state)
    next_state["triage_summary"] = "\n\n".join(triage_text_parts) or "Email triage completed."
    next_state["step"] = "triaged"
    return next_state  # type: ignore[return-value]



