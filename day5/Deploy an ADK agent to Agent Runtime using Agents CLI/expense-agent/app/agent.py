# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import google.auth
from pydantic import BaseModel

from google.adk.apps import App
from google.adk.workflow import Workflow
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context

try:
    _, project_id = google.auth.default()
    os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
except Exception:
    os.environ["GOOGLE_CLOUD_PROJECT"] = "local-test-project"
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"

class ExpenseClaim(BaseModel):
    amount: float
    description: str

def route_expense(node_input: ExpenseClaim):
    if node_input.amount < 100:
        return Event(output=node_input, route="auto_approve")
    else:
        return Event(output=node_input, route="review")

def auto_approve(node_input: ExpenseClaim):
    return Event(output={"status": "Approved", "amount": node_input.amount, "reason": "Automatically approved for being under $100"})

async def review_agent(ctx: Context, node_input: ExpenseClaim):
    if not ctx.resume_inputs:
        yield RequestInput(
            interrupt_id="review_expense", 
            message=f"Please review this expense claim for ${node_input.amount}: {node_input.description}. (Approve/Reject)"
        )
        return
    
    decision = ctx.resume_inputs["review_expense"]
    yield Event(output={"status": decision, "amount": node_input.amount, "reason": "Manual human review"})

from google.adk.workflow import Workflow, Edge, FunctionNode, START

route_node = FunctionNode(func=route_expense, name="route_expense")
auto_approve_node = FunctionNode(func=auto_approve, name="auto_approve")
review_node = FunctionNode(func=review_agent, name="review_agent")

root_agent = Workflow(
    name="expense_agent",
    input_schema=ExpenseClaim,
    edges=[
        Edge(from_node=START, to_node=route_node),
        Edge(from_node=route_node, to_node=auto_approve_node, route="auto_approve"),
        Edge(from_node=route_node, to_node=review_node, route="review"),
    ]
)

app = App(
    root_agent=root_agent,
    name="app",
)
