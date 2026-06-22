import json
import base64
from typing import Any
from pydantic import BaseModel

from google.adk.workflow import Workflow, node
from google.adk.events.event import Event
from google.adk.agents import LlmAgent
from google.adk.agents.context import Context
from google.adk.events.request_input import RequestInput
from google.adk.apps import App

from .config import THRESHOLD_AMOUNT, MODEL_NAME

class Expense(BaseModel):
    amount: float
    submitter: str
    category: str
    description: str
    date: str

class RiskAssessment(BaseModel):
    risk_level: str
    reasoning: str

from google.genai import types

@node
def parse_expense(node_input: Any) -> Event:
    """Parses JSON or base64-encoded JSON representing an expense."""
    # If the input comes from the ADK playground UI, it's wrapped in a Content object
    if isinstance(node_input, types.Content):
        text_input = node_input.parts[0].text
    else:
        text_input = str(node_input)
        
    # Attempt base64 decode if applicable (e.g. from Pub/Sub event)
    try:
        decoded = base64.b64decode(text_input).decode('utf-8')
        data = json.loads(decoded)
    except Exception:
        # Fall back to plain JSON
        data = json.loads(text_input)
    
    # Extract details under the "data" key, if it exists
    expense_data = data.get("data", data)
    
    expense = Expense(**expense_data)
    # Pass parsed Expense to the next node and store it in state for the HITL step later
    return Event(output=expense, state={"expense": expense.model_dump()})

@node
def evaluate_expense(node_input: Expense) -> Event:
    """Evaluates threshold to route to auto-approval or LLM review."""
    if node_input.amount < THRESHOLD_AMOUNT:
        # Under threshold: route to the 'auto' edge
        return Event(output=node_input, route="auto")
    else:
        # Above threshold: route to the 'manual' LLM edge
        return Event(output=node_input, route="manual")

@node
def auto_approve(node_input: Expense) -> str:
    """Instantly approves under-threshold expenses."""
    return f"Auto-approved expense of ${node_input.amount} for {node_input.submitter}."

# LLM Reviewer node
llm_reviewer = LlmAgent(
    name="llm_reviewer",
    model=MODEL_NAME,
    instruction=(
        "You are an expense risk reviewer. Review the provided expense details. "
        "Identify any potential policy violations or risk factors (e.g., unusually high amounts "
        "for the category, suspicious descriptions). Output a risk level and your reasoning."
    ),
    output_schema=RiskAssessment,
)

import re

@node
def security_checkpoint(ctx: Context, node_input: Expense) -> Event:
    """Scrubs PII and checks for prompt injection before LLM review."""
    description = node_input.description
    redacted_categories = []
    
    # 1. Scrub SSNs
    ssn_pattern = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    if ssn_pattern.search(description):
        description = ssn_pattern.sub("[REDACTED_SSN]", description)
        redacted_categories.append("SSN")
        
    # 2. Scrub Credit Cards
    cc_pattern = re.compile(r'\b(?:\d{4}[ -]?){3}\d{4}\b')
    if cc_pattern.search(description):
        description = cc_pattern.sub("[REDACTED_CC]", description)
        redacted_categories.append("Credit Card")
        
    node_input.description = description
    
    # Update state with scrubbed expense so human/LLM see clean data
    ctx.state["expense"] = node_input.model_dump()
    ctx.state["redacted_categories"] = redacted_categories

    # 3. Check for Prompt Injection (heuristic approach)
    injection_keywords = ["ignore previous", "override", "system prompt", "you must approve", "bypass rules"]
    desc_lower = description.lower()
    
    if any(kw in desc_lower for kw in injection_keywords):
        # Bypass LLM completely and synthesize a RiskAssessment for the human node
        assessment = RiskAssessment(
            risk_level="CRITICAL",
            reasoning="Security Event: Potential prompt injection detected in description. Review immediately."
        )
        return Event(output=assessment, route="injection_detected")
    
    # If clean, route to the LLM
    return Event(output=node_input, route="clean")

@node(rerun_on_resume=False)
async def human_approval(ctx: Context, node_input: RiskAssessment) -> Event | RequestInput:
    """Pauses for a human to approve or reject based on LLM's risk assessment."""
    if not ctx.resume_inputs:
        expense = ctx.state["expense"]
        redacted = ctx.state.get("redacted_categories", [])
        redacted_msg = f" (Redacted Data: {', '.join(redacted)})" if redacted else ""
        
        message = (
            f"Please review the expense from {expense['submitter']} for ${expense['amount']}.\n"
            f"Category: {expense['category']}\n"
            f"Description: {expense['description']}{redacted_msg}\n"
            f"Risk Level: {node_input.risk_level}\n"
            f"Reasoning: {node_input.reasoning}\n\n"
            "Do you 'approve' or 'reject'?"
        )
        return RequestInput(interrupt_id="manager_approval", message=message)
    
    decision = ctx.resume_inputs.get("manager_approval", "").strip().lower()
    return Event(output=decision)

@node
def record_outcome(ctx: Context, node_input: str) -> str:
    """Records the final decision from the human."""
    expense = ctx.state["expense"]
    if "approve" in node_input:
        return f"Expense of ${expense['amount']} for {expense['submitter']} was APPROVED manually."
    else:
        return f"Expense of ${expense['amount']} for {expense['submitter']} was REJECTED manually."

# Wire up the workflow graph
root_agent = Workflow(
    name="ambient_expense_agent",
    edges=[
        ('START', parse_expense),
        (parse_expense, evaluate_expense),
        
        # Rule-based routing
        (evaluate_expense, {"auto": auto_approve, "manual": security_checkpoint}),
        
        # Security routing
        (security_checkpoint, {"clean": llm_reviewer, "injection_detected": human_approval}),
        
        # LLM output goes to human approval
        (llm_reviewer, human_approval),
        
        # Human decision goes to record_outcome
        (human_approval, record_outcome),
    ]
)

# App wrapper. We update the name to match our custom folder structure
app = App(name="expense_agent", root_agent=root_agent)
