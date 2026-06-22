import os
import json
import base64
import logging

import google.auth
from fastapi import FastAPI, Request
from google.adk.cli.fast_api import get_fast_api_app
from google.genai import types
from google.adk.runners import InMemoryRunner

from expense_agent.app_utils.telemetry import setup_telemetry
from expense_agent.app_utils.typing import Feedback
from expense_agent.agent import app as agent_app

# Set up standard Python logging for console logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

setup_telemetry()
try:
    _, project_id = google.auth.default()
except Exception:
    project_id = None

allow_origins = (
    os.getenv("ALLOW_ORIGINS", "").split(",") if os.getenv("ALLOW_ORIGINS") else None
)

logs_bucket_name = os.environ.get("LOGS_BUCKET_NAME")

AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
session_service_uri = None
artifact_service_uri = f"gs://{logs_bucket_name}" if logs_bucket_name else None

# Set otel_to_cloud=False
app: FastAPI = get_fast_api_app(
    agents_dir=AGENT_DIR,
    web=True,
    artifact_service_uri=artifact_service_uri,
    allow_origins=allow_origins,
    session_service_uri=session_service_uri,
    otel_to_cloud=False,
)
app.title = "ambient-expense-agent"
app.description = "API for interacting with the Agent ambient-expense-agent"

# Define runner locally to process pub/sub messages
runner = InMemoryRunner(app=agent_app)

@app.post("/pubsub")
async def handle_pubsub(request: Request):
    """Handles incoming Pub/Sub push messages and feeds them to the workflow."""
    envelope = await request.json()
    
    message = envelope.get("message", {})
    subscription_full = envelope.get("subscription", "default_sub")
    
    # Normalize the Pub/Sub subscription path down to a short name
    subscription_short = subscription_full.split("/")[-1]
    
    data_b64 = message.get("data", "")
    try:
        decoded_str = base64.b64decode(data_b64).decode("utf-8")
        payload = json.loads(decoded_str)
    except Exception as e:
        logger.error(f"Failed to decode base64 or parse JSON: {e}")
        payload = {"data": data_b64}
        
    logger.info(f"Received pubsub payload from {subscription_short}: {payload}")
    
    user_id = "pubsub_system"
    session_id = f"pubsub_{subscription_short}"
    
    try:
        session = await runner.session_service.get_session(session_id=session_id)
    except Exception:
        session = await runner.session_service.create_session(app_name="ambient_expense_agent", user_id=user_id, session_id=session_id)
        
    content = types.Content(role="user", parts=[types.Part.from_text(text=json.dumps(payload))])
    
    logger.info(f"Triggering workflow for session {session.id}...")
    
    async for event in runner.run_async(user_id=user_id, session_id=session.id, new_message=content):
        if hasattr(event, "request_input") and getattr(event, "request_input"):
            logger.info(f"Workflow paused for Human-in-the-Loop [Interrupt ID: {event.request_input.interrupt_id}]")
        elif getattr(event, "output", None):
            logger.info(f"Workflow Output: {event.output}")
            
    return {"status": "ok", "session_id": session.id}

@app.post("/feedback")
def collect_feedback(feedback: Feedback) -> dict[str, str]:
    logger.info(f"Feedback received: {feedback.model_dump()}")
    return {"status": "success"}

if __name__ == "__main__":
    import uvicorn
    # Serving on port 8080 as requested
    uvicorn.run(app, host="0.0.0.0", port=8080)
