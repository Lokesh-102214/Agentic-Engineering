import asyncio
import json
from google.genai import types
from expense_agent.agent import app
from google.adk.runners import InMemoryRunner

async def main():
    runner = InMemoryRunner(app=app)
    # Create a session so it can be resumed
    session = await runner.session_service.create_session(app_name="expense_agent", user_id="test_user")
    
    payload = {
        "amount": 150.0,
        "submitter": "alice@company.com",
        "category": "software",
        "description": "IDE License",
        "date": "2026-06-06"
    }
    
    message = types.Content(role="user", parts=[types.Part.from_text(text=json.dumps(payload))])
    
    print(f"--- Sending Payload to Session {session.id} ---")
    async for event in runner.run_async(user_id="test_user", session_id=session.id, new_message=message):
        if event.request_input:
            print("\n[WORKFLOW PAUSED FOR HITL]")
            print(f"Interrupt ID: {event.request_input.interrupt_id}")
            print(f"Message: {event.request_input.message}")
        if event.output:
            print(f"\n[OUTPUT] {event.output}")

if __name__ == "__main__":
    asyncio.run(main())
