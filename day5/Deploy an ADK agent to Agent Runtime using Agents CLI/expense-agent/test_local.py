import asyncio
from google.genai import types
from google.adk.runners import InMemoryRunner
from app.agent import app
from google.adk.events.request_input import RequestInput

async def run_tests():
    runner = InMemoryRunner(app=app)
    
    # Test 1: $50 meal
    print("=== TEST 1: $50 Meal (< $100) ===")
    session1 = await runner.session_service.create_session(app_name="app", user_id="test_user")
    input1 = types.Content(role="user", parts=[types.Part.from_text(text='{"amount": 50.0, "description": "standard meal"}')])
    
    async for event in runner.run_async(user_id="test_user", session_id=session1.id, new_message=input1):
        if event.output is not None:
            print("Final Output:", event.output)
            
    print("\n=== TEST 2: $150 Client Dinner (>= $100) ===")
    session2 = await runner.session_service.create_session(app_name="app", user_id="test_user")
    input2 = types.Content(role="user", parts=[types.Part.from_text(text='{"amount": 150.0, "description": "client dinner"}')])
    
    async for event in runner.run_async(user_id="test_user", session_id=session2.id, new_message=input2):
        print(f"DEBUG Event: {type(event)} = {event}")
        if isinstance(event, RequestInput):
            print(f"Workflow paused! Requesting input: {event.message}")
            print("Human responds: 'Approve'")
            
            # Resume the workflow
            async for resume_event in runner.resume_async(
                user_id="test_user", 
                session_id=session2.id, 
                interrupt_id=event.interrupt_id,
                response="Approve"
            ):
                print(f"DEBUG Resume Event: {type(resume_event)} = {resume_event}")
                if resume_event.output is not None:
                    print("Final Output:", resume_event.output)
        elif event.output is not None:
            print("Final Output:", event.output)

if __name__ == "__main__":
    asyncio.run(run_tests())
