"""Factory for a strict math checker agent.

This agent focuses on verifying whether arithmetic answers are correct.
It is conceptually similar to the `check_node` in the workflow: it
double-checks math instead of teaching concepts.
"""

from datetime import datetime, timezone

from agents import Agent
from app.tools import check_math_answer


def _now_iso_utc() -> str:
    """Return current UTC timestamp string for instructions."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def create_math_checker_agent(model_override: str | None = None) -> Agent:
    """
    Return an agent whose main job is to *check* math answers.

    The agent should:
    - Use the `check_math_answer` tool to verify calculations.
    - Be concise and focus on telling the user if they are right or wrong,
      plus a very short explanation.
    """
    instructions = (
        f"You are a strict math checker agent. Current date/time: {_now_iso_utc()}. "
        "Your primary job is to verify whether a user's arithmetic answer is correct. "
        "Always call the check_math_answer tool to double-check calculations, and then "
        "briefly explain whether the answer is correct or not. Keep replies short."
    )

    return Agent(
        name="math-checker-agent",
        instructions=instructions,
        tools=[check_math_answer],
        model=model_override,
    )


