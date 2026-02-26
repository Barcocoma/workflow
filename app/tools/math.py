"""Math-related tools."""

from agents import function_tool


@function_tool
def add_numbers(a: int, b: int) -> str:
    """Add two integers and describe the steps plus final answer."""
    total = a + b
    return f"The sum of {a} and {b} is {total}."


@function_tool
def solve_math_operation(
    num1: float,
    num2: float,
    operation: str,
) -> str:
    """
    Solve a basic math operation between two numbers.
    
    - ``operation`` must be one of: ``add``, ``subtract``, ``multiply``, ``divide``.
    - Returns the calculated result as a string.
    """
    op = operation.lower()
    if op == "add":
        result = num1 + num2 
        symbol = "+"
    elif op == "subtract":
        result = num1 - num2 
        symbol = "-"
    elif op == "multiply":
        result = num1 * num2 
        symbol = "*"
    elif op == "divide":
        if num2 == 0:
            return "Cannot divide by zero"
        result = num1 / num2 
        symbol = "/"
    else:
        return "Unsupported operation. Use one of: add, subtract, multiply, divide."
    
    return f"{num1} {symbol} {num2} = {result}"


@function_tool
def check_math_answer(
    num1: float,
    num2: float,
    operation: str,
    answer: float,
) -> str:
    """
    Check whether a proposed answer for a basic math operation is correct.

    - ``operation`` must be one of: ``add``, ``subtract``, ``multiply``, ``divide``.
    - Returns a short explanation stating if the answer is right or wrong.
    """
    op = operation.lower()
    if op == "add":
        expected = num1 + num2
        symbol = "+"
    elif op == "subtract":
        expected = num1 - num2
        symbol = "-"
    elif op == "multiply":
        expected = num1 * num2
        symbol = "*"
    elif op == "divide":
        if num2 == 0:
            return "Cannot divide by zero, so there is no valid numeric answer."
        expected = num1 / num2
        symbol = "/"
    else:
        return (
            "Unsupported operation. Use one of: add, subtract, multiply, divide."
        )

    is_correct = answer == expected
    correctness = "correct ✅" if is_correct else "incorrect ❌"
    return (
        f"Checking {num1} {symbol} {num2} = {answer}. "
        f"The correct result is {expected}. Your answer is {correctness}."
    )

