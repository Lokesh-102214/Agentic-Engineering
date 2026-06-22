import asyncio
from google.adk.runners import InMemoryRunner
from google.genai import types
from dotenv import load_dotenv
load_dotenv()
from app.agent import app

async def main():
    runner = InMemoryRunner(app=app)
    session = await runner.session_service.create_session(app_name="app", user_id="test_user")
    
    with open("output.txt", "w", encoding="utf-8") as f:
        f.write("USER: How long does standard delivery take?\n")
        async for event in runner.run_async(
            user_id="test_user",
            session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part.from_text(text="How long does standard delivery take?")]),
        ):
            if event.content:
                f.write(f"AGENT: {event.content.parts[0].text}\n")

if __name__ == "__main__":
    asyncio.run(main())
