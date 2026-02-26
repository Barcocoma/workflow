"""Check node for verifying math results.

This acts like a simple \"math checker agent\" that double-checks the
results produced by ``calculate_node`` and updates the workflow step.
"""

from .state import WorkflowState


def check_node(state: WorkflowState) -> WorkflowState:
    """
    Verify that the calculated results in the state are mathematically correct.

    This node recomputes the operations from ``num1`` and ``num2`` and compares
    them against the stored results. It prints a small report and then marks
    the step as ``\"checked\"``.
    """
    num1 = state["num1"]
    num2 = state["num2"]

    print("🔎 Check Node: Verifying calculated results...")

    expected_add = num1 + num2
    expected_subtract = num1 - num2
    expected_multiply = num1 * num2

    if num2 == 0:
        expected_divide = "Cannot divide by zero"
    else:
        expected_divide = str(num1 / num2)

    add_ok = state["add_result"] == expected_add
    sub_ok = state["subtract_result"] == expected_subtract
    mul_ok = state["multiply_result"] == expected_multiply
    div_ok = state["divide_result"] == expected_divide

    print(f"  ➕ Addition correct?      {add_ok}")
    print(f"  ➖ Subtraction correct?   {sub_ok}")
    print(f"  ✖️  Multiplication correct? {mul_ok}")
    print(f"  ➗ Division correct?      {div_ok}")

    all_ok = add_ok and sub_ok and mul_ok and div_ok
    if all_ok:
        print("✅ All math results are correct.")
        check_status = "correct"
    else:
        print("❌ One or more results are incorrect.")
        check_status = "wrong"

    return {
        **state,
        "step": "checked",
        "check_all_ok": all_ok,
        "check_status": check_status,
    }


