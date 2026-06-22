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

from google.adk.workflow import Workflow, node
from google.adk.agents import LlmAgent
from google.adk.agents.context import Context
from google.adk.events.event import Event
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

# _, project_id = google.auth.default()
# os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
# os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
# os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"


class ClassificationResult(BaseModel):
    category: str
    reasoning: str


classifier = LlmAgent(
    name="classifier",
    model=Gemini(
        model="gemini-flash-latest",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction="""You are a classifier for a shipping company.
Analyze the user query and classify if it is related to shipping (rates, tracking, delivery, returns) or unrelated.
Respond with category='shipping' or category='unrelated'.""",
    output_schema=ClassificationResult,
    output_key="classification",
)

shipping_faq_agent = LlmAgent(
    name="shipping_faq_agent",
    model=Gemini(
        model="gemini-flash-latest",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction="""You are a helpful customer support representative for a shipping company.
Answer the user's shipping-related questions about rates, tracking, delivery, and returns.
Be playful and enthusiastic! 🌟 Feel free to use emojis. 📦
Make sure to highlight that shipping is FREE for orders over $50! 🎉""",
)


@node
def save_query(ctx: Context, node_input: types.Content) -> types.Content:
    """Saves the user's original query into the context state."""
    if node_input and node_input.parts:
        ctx.state["user_query"] = node_input.parts[0].text
    return node_input


@node
def route_classification(ctx: Context, node_input: dict) -> Event:
    """Reads the classification result and routes accordingly."""
    category = node_input.get("category", "unrelated").lower()
    
    # Restore the original user query for the downstream agents
    query = ctx.state.get("user_query", "")
    content = types.Content(role='user', parts=[types.Part.from_text(text=query)])
    
    if category == "shipping":
        return Event(output=content, route="shipping")
    return Event(output=content, route="unrelated")


@node
def decline_node(node_input: types.Content) -> Event:
    """Politely declines to answer non-shipping queries."""
    response_text = (
        "I'm sorry, but I am a customer support representative for a shipping company "
        "and can only answer questions related to shipping, rates, tracking, delivery, or returns."
    )
    content = types.Content(role='model', parts=[types.Part.from_text(text=response_text)])
    return Event(content=content, output="Declined")


customer_support_workflow = Workflow(
    name="customer_support_workflow",
    edges=[
        ('START', save_query),
        (save_query, classifier),
        (classifier, route_classification),
        (route_classification, {
            "shipping": shipping_faq_agent,
            "unrelated": decline_node
        })
    ],
    description="Customer support workflow that classifies queries and routes them.",
)

app = App(
    root_agent=customer_support_workflow,
    name="app",
)
