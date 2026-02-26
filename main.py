import json
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import OpenAI

from agents import execute_tool_by_name, get_tool_specs
from app.agents import (
    create_zoey_agent,
    create_math_checker_agent,
    create_math_solver_agent,
    create_email_triage_agent,
    create_advanced_email_triage_agent,
)
from workflow.basic_workflow import run_workflow
from workflow.email_workflow import run_email_workflow
from workflow.meeting_workflow import run_meeting_workflow
from workflow.nodes.basic.check_node import check_node
from workflow.nodes.basic.state import WorkflowState

app = FastAPI()


class ChatRequest(BaseModel):
    prompt: str


class ZoeyChatRequest(BaseModel):
    prompt: str
    model: str | None = None


class MathWorkflowRequest(BaseModel):
    num1: float
    num2: float


class MathCheckerRequest(BaseModel):
    """Request body for the math checker agent endpoint.
    
    Only requires num1 and num2. The agent will automatically check
    all 4 operations (addition, subtraction, multiplication, division)
    using the workflow results.
    """

    num1: float
    num2: float
    model: str | None = None


class MathCheckerAllRequest(BaseModel):
    """
    Request body for checking all basic operations at once.

    The user can optionally provide answers for any subset of operations.
    """

    num1: float
    num2: float
    addition: float | None = None
    subtraction: float | None = None
    multiplication: float | None = None
    division: float | None = None
    model: str | None = None


class EmailItem(BaseModel):
    sender: str
    subject: str
    body: str
    received_at: str | None = None


class AdvancedEmailTriageRequest(BaseModel):
    emails: list[EmailItem]
    model: str | None = None


class EmailWorkflowRequest(BaseModel):
    emails: list[EmailItem]


class MeetingWorkflowRequest(BaseModel):
    request: str
    participants: list[str] | None = None
    candidate_dates: list[str] | None = None


def _get_openai_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        # Fail fast with a helpful error when the key is missing.
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not set")
    return OpenAI(api_key=api_key)


@app.get("/health")
def health_check():
    """Return a simple health status response."""
    return {"status": "ok"}


@app.post("/agent/chat")
def chat(request: ChatRequest):
    """Minimal chat endpoint that forwards the prompt to OpenAI."""
    client = _get_openai_client()
    try:
        response = client.chat.completions.create(
            model="gpt-4o",  # Swap to another model if preferred.
            messages=[{"role": "user", "content": request.prompt}],
        )
        # Return the first choice text content.
        return {"reply": response.choices[0].message.content}
    except Exception as exc:  # Broad catch to relay useful error info.
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/agent/zoey/chat")
def zoey_chat(request: ZoeyChatRequest):
    """Chat with the Zoey agent, which can call math tools."""
    agent = create_zoey_agent(model_override=request.model)
    client = _get_openai_client()

    messages = [
        {"role": "system", "content": agent.instructions},
        {"role": "user", "content": request.prompt},
    ]
    tools = get_tool_specs(agent.tools)
    model = agent.model or "gpt-4o-mini"

    try:
        first = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )
        first_message = first.choices[0].message

        # If the model decides to invoke a tool, execute and follow up.
        if first_message.tool_calls:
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
                        for call in first_message.tool_calls
                    ],
                }
            )

            for call in first_message.tool_calls:
                args = json.loads(call.function.arguments or "{}")
                result = execute_tool_by_name(agent.tools, call.function.name, args)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": str(result),
                    }
                )

            follow_up = client.chat.completions.create(
                model=model,
                messages=messages,
            )
            return {"reply": follow_up.choices[0].message.content}

        # No tool use; return the first reply.
        return {"reply": first_message.content}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/agent/math-checker/check")
def math_checker(request: MathCheckerRequest):
    """
    Flow: Math Solver Agent → Check Node → Math Checker Agent → Final Response
    
    This endpoint:
    1. Math Solver Agent (AI) solves all 4 operations
    2. Check Node verifies the results
    3. Math Checker Agent (AI) provides explanations
    4. Returns detailed report
    
    No need to specify operation or answer - it solves and checks everything automatically!
    """
    num1 = request.num1
    num2 = request.num2
    
    # Step 1: Math Solver Agent solves the math
    solver_agent = create_math_solver_agent(model_override=request.model)
    client = _get_openai_client()
    
    solver_prompt = f"""Solve all 4 basic math operations for {num1} and {num2}.
Use solve_math_operation tool 4 times: add, subtract, multiply, divide.
Return the results clearly."""
    
    solver_messages = [
        {"role": "system", "content": solver_agent.instructions},
        {"role": "user", "content": solver_prompt},
    ]
    solver_tools = get_tool_specs(solver_agent.tools)
    model = solver_agent.model or "gpt-4o-mini"
    
    # Get solutions from Math Solver Agent
    solver_results = {}
    try:
        max_iter = 10
        iter_count = 0
        while iter_count < max_iter:
            iter_count += 1
            response = client.chat.completions.create(
                model=model,
                messages=solver_messages,
                tools=solver_tools,
                tool_choice="auto",
            )
            msg = response.choices[0].message
            solver_messages.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in (msg.tool_calls or [])
                ],
            })
            
            if not msg.tool_calls:
                break
                
            for call in msg.tool_calls:
                args = json.loads(call.function.arguments or "{}")
                result = execute_tool_by_name(solver_agent.tools, call.function.name, args)
                solver_results[args.get("operation", "")] = result
                solver_messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": str(result),
                })
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Math Solver Agent error: {str(exc)}")
    
    # Parse solver results to extract numeric values
    # Format: "10 + 5 = 15.0" -> extract 15.0
    def extract_result(text: str, operation: str) -> float | str:
        try:
            if "Cannot divide" in text:
                return "Cannot divide by zero"
            parts = text.split("=")
            if len(parts) > 1:
                value = parts[-1].strip()
                if operation == "divide":
                    return value
                return float(value)
        except:
            pass
        return 0.0
    
    addition = extract_result(solver_results.get("add", ""), "add")
    subtraction = extract_result(solver_results.get("subtract", ""), "subtract")
    multiplication = extract_result(solver_results.get("multiply", ""), "multiply")
    division = extract_result(solver_results.get("divide", ""), "divide")
    
    # Step 2: Check Node verifies the results
    state: WorkflowState = {
        "num1": num1,
        "num2": num2,
        "add_result": addition if isinstance(addition, (int, float)) else 0.0,
        "subtract_result": subtraction if isinstance(subtraction, (int, float)) else 0.0,
        "multiply_result": multiplication if isinstance(multiplication, (int, float)) else 0.0,
        "divide_result": division,
        "step": "calculated",
    }
    checked_state = check_node(state)
    
    # Use checked_state results (from check_node)
    final_addition = checked_state["add_result"]
    final_subtraction = checked_state["subtract_result"]
    final_multiplication = checked_state["multiply_result"]
    final_division = checked_state["divide_result"]
    
    # Get check results from check_node
    add_ok = checked_state.get("check_all_ok", False) or (final_addition == (num1 + num2))
    sub_ok = final_subtraction == (num1 - num2)
    mul_ok = final_multiplication == (num1 * num2)
    div_ok = final_division == (str(num1 / num2) if num2 != 0 else "Cannot divide by zero")
    
    # Calculate expected values for Math Checker Agent
    expected_add = num1 + num2
    expected_sub = num1 - num2
    expected_mul = num1 * num2
    if num2 == 0:
        expected_div = "Cannot divide by zero"
    else:
        expected_div = str(num1 / num2)
    
    # Step 3: Math Checker Agent provides explanations
    checker_agent = create_math_checker_agent(model_override=request.model)
    
    # Prompt asking for short explanations
    user_prompt = f"""Check these 4 math operations for {num1} and {num2}:

1. Addition: {num1} + {num2} = {final_addition} (Expected: {expected_add})
2. Subtraction: {num1} - {num2} = {final_subtraction} (Expected: {expected_sub})
3. Multiplication: {num1} × {num2} = {final_multiplication} (Expected: {expected_mul})
4. Division: {num1} ÷ {num2} = {final_division} (Expected: {expected_div})

Use check_math_answer tool 4 times (once for each: add, subtract, multiply, divide).

After checking, provide SHORT explanations for each operation:
- If correct: Brief one-line explanation why it's correct
- If wrong: Brief one-line explanation why it's wrong and the correct answer

Keep explanations concise and to the point."""

    messages = [
        {"role": "system", "content": checker_agent.instructions},
        {"role": "user", "content": user_prompt},
    ]
    tools = get_tool_specs(checker_agent.tools)
    checker_model = checker_agent.model or "gpt-4o-mini"

    try:
        # Loop to handle multiple tool calls (one for each operation)
        max_iterations = 10  # Safety limit
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            # Call the model
            response = client.chat.completions.create(
                model=checker_model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
            )
            message = response.choices[0].message
            
            # Add the assistant's message
            messages.append({
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in (message.tool_calls or [])
                ],
            })
            
            # If no tool calls, we're done - return the detailed response
            if not message.tool_calls:
                return {
                    "num1": num1,
                    "num2": num2,
                    "results": {
                        "addition": addition,
                        "subtraction": subtraction,
                        "multiplication": multiplication,
                        "division": division,
                    },
                    "status": "completed",
                    "check": {
                        "all_ok": add_ok and sub_ok and mul_ok and div_ok,
                        "status": "correct" if (add_ok and sub_ok and mul_ok and div_ok) else "wrong",
                        "breakdown": {
                            "addition_ok": add_ok,
                            "subtraction_ok": sub_ok,
                            "multiplication_ok": mul_ok,
                            "division_ok": div_ok,
                        },
                    },
                    "explanations": message.content or "All operations checked.",
                }
            
            # Execute all tool calls
            for call in message.tool_calls:
                args = json.loads(call.function.arguments or "{}")
                result = execute_tool_by_name(checker_agent.tools, call.function.name, args)
                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": str(result),
                })
        
        # If we hit max iterations, get a final response
        final_response = client.chat.completions.create(
            model=checker_model,
            messages=messages,
        )
        return {
            "num1": num1,
            "num2": num2,
            "results": {
                "addition": final_addition,
                "subtraction": final_subtraction,
                "multiplication": final_multiplication,
                "division": final_division,
            },
            "status": "completed",
            "check": {
                "all_ok": add_ok and sub_ok and mul_ok and div_ok,
                "status": "correct" if (add_ok and sub_ok and mul_ok and div_ok) else "wrong",
                "breakdown": {
                    "addition_ok": add_ok,
                    "subtraction_ok": sub_ok,
                    "multiplication_ok": mul_ok,
                    "division_ok": div_ok,
                },
            },
            "explanations": final_response.choices[0].message.content or "All operations checked.",
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/agent/email/advanced-triage")
def advanced_email_triage(request: AdvancedEmailTriageRequest):
    """
    Use the advanced email triage agent to classify and prioritize emails.

    Request body:
    - emails: list of {sender, subject, body, received_at?}
    - model: optional model override
    """
    agent = create_advanced_email_triage_agent(model_override=request.model)
    client = _get_openai_client()

    # Package emails in a structured way the agent can easily consume.
    emails_payload = [
        {
            "sender": email.sender,
            "subject": email.subject,
            "body": email.body,
            "received_at": email.received_at,
        }
        for email in request.emails
    ]

    messages = [
        {"role": "system", "content": agent.instructions},
        {
            "role": "user",
            "content": (
                "Here is a batch of emails in JSON format. "
                "For any email where the user wants to send a reply, you should both: "
                "1) plan/describe the triage result, and 2) actually send the reply "
                "using the send_email tool.\n\n"
                + json.dumps({"emails": emails_payload}, ensure_ascii=False)
            ),
        },
    ]
    tools = get_tool_specs(agent.tools)
    model = agent.model or "gpt-4o-mini"

    try:
        # First call – let the model decide whether to call tools.
        first = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )
        first_message = first.choices[0].message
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
            return {
                "reply": follow_up.choices[0].message.content,
            }

        # No tool calls: just return the first reply.
        return {
            "reply": first_message.content,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

@app.post("/workflow/math")
def math_workflow(request: MathWorkflowRequest):
    """
    Execute the basic math workflow with two numbers.
    
    This workflow performs all 4 basic math operations:
    - Addition
    - Subtraction
    - Multiplication
    - Division (with zero handling)
    """
    try:
        # Run the workflow
        result = run_workflow(request.num1, request.num2)
        
        # Core results from the workflow
        num1 = result["num1"]
        num2 = result["num2"]
        addition = result["add_result"]
        subtraction = result["subtract_result"]
        multiplication = result["multiply_result"]
        division = result["divide_result"]

        # Derive checker status here as a fallback in case the check_node
        # did not annotate the state (or to keep things explicit in the API).
        expected_add = num1 + num2
        expected_sub = num1 - num2
        expected_mul = num1 * num2
        if num2 == 0:
            expected_div = "Cannot divide by zero"
        else:
            expected_div = str(num1 / num2)

        add_ok = addition == expected_add
        sub_ok = subtraction == expected_sub
        mul_ok = multiplication == expected_mul
        div_ok = division == expected_div

        all_ok = add_ok and sub_ok and mul_ok and div_ok
        check_status = "correct" if all_ok else "wrong"

        # Return the results plus explicit checker info
        return {
            "num1": num1,
            "num2": num2,
            "results": {
                "addition": final_addition,
                "subtraction": final_subtraction,
                "multiplication": final_multiplication,
                "division": final_division,
            },
            "status": result["step"],
            "check": {
                "all_ok": all_ok,
                "status": check_status,
                "breakdown": {
                    "addition_ok": add_ok,
                    "subtraction_ok": sub_ok,
                    "multiplication_ok": mul_ok,
                    "division_ok": div_ok,
                },
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/workflow/email")
def email_workflow(request: EmailWorkflowRequest):
    """
    Execute the email triage + send workflow (LangGraph-based).

    This will:
    - Pass the emails through the LangGraph workflow
    - Let the advanced email agent triage and send replies via send_email
    - Return the final workflow state including triage_summary
    """
    try:
        emails_payload = [
            {
                "sender": email.sender,
                "subject": email.subject,
                "body": email.body,
                "received_at": email.received_at,
            }
            for email in request.emails
        ]

        result = run_email_workflow(emails_payload)

        return {
            "status": result["step"],
            "triage_summary": result.get("triage_summary"),
            "emails": result["emails"],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/workflow/meeting")
def meeting_workflow(request: MeetingWorkflowRequest):
    """
    Execute the meeting scheduling workflow (LangGraph-based).

    This will:
    - Parse the free-text meeting request
    - Use the meeting scheduler agent to propose time slots
    - Optionally send a confirmation email
    - Return structured suggestions and any email send result
    """
    try:
        result = run_meeting_workflow(
            request=request.request,
            participants=request.participants,
            candidate_dates=request.candidate_dates,
        )

        return {
            "status": result["step"],
            "request": result["request"],
            "participants": result.get("participants"),
            "candidate_dates": result.get("candidate_dates"),
            "suggestions": result.get("suggestions"),
            "email_confirmation_result": result.get("email_confirmation_result"),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

