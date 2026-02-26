"""Factory for a math solver agent.

This agent solves basic math operations using AI.
"""

from datetime import datetime, timezone

from agents import Agent
from app.tools import solve_math_operation


def _now_iso_utc() -> str:
    """Return current UTC timestamp string for instructions."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def create_math_solver_agent(model_override: str | None = None) -> Agent:
    """
    Return an agent whose main job is to *solve* math problems.
    
    The agent should:
    - Use the solve_math_operation tool to calculate all 4 basic operations
    - Solve addition, subtraction, multiplication, and division
    - Return the calculated results
    """
    instructions = (
        f"You are a math solver agent. Current date/time: {_now_iso_utc()}. "
        "Your primary job is to solve basic math operations. "
        "When given two numbers, use the solve_math_operation tool FOUR times "
        "to calculate: add, subtract, multiply, and divide. "
        "Return all four results clearly."
    )
    
    return Agent(
        name="math-solver-agent",
        instructions=instructions,
        tools=[solve_math_operation],
        model=model_override,
    )

