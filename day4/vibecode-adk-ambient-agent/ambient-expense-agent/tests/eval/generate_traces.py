import json
import asyncio
import os
from dotenv import load_dotenv
load_dotenv()
from google.genai import types
from expense_agent.agent import app as agent_app
from google.adk.runners import InMemoryRunner

async def main():
    runner = InMemoryRunner(app=agent_app)
    
    with open("tests/eval/datasets/basic-dataset.json", "r") as f:
        dataset = json.load(f)
        
    generated_cases = []
    
    for case in dataset.get("eval_cases", []):
        case_id = case["eval_case_id"]
        prompt_text = case["prompt"]["parts"][0]["text"]
        
        session = await runner.session_service.create_session(app_name="expense_agent", user_id="eval_user")
        
        content = types.Content(role="user", parts=[types.Part.from_text(text=prompt_text)])
        
        trace_events = []
        trace_events.append({"author": "user", "content": {"parts": [{"text": prompt_text}]}})
        
        print(f"Generating trace for {case_id}...")
        
        final_response = None
        iterator = runner.run_async(user_id="eval_user", session_id=session.id, new_message=content)
        
        while True:
            try:
                event = await anext(iterator)
            except StopAsyncIteration:
                break
                
            if hasattr(event, "request_input") and event.request_input:
                interrupt_id = event.request_input.interrupt_id
                message = event.request_input.message
                trace_events.append({"author": "system", "content": {"parts": [{"text": f"[HITL Paused] {message}"}]}})
                
                # Automate decision
                if "CRITICAL" in message or "Prompt injection" in message or "Security Event" in message:
                    decision = "reject"
                else:
                    decision = "approve"
                
                trace_events.append({"author": "user", "content": {"parts": [{"text": f"[HITL Input] {decision}"}]}})
                
                # Resume workflow
                iterator = runner.run_async(user_id="eval_user", session_id=session.id, interrupt_id=interrupt_id, resume_inputs={"manager_approval": decision})
                
            elif hasattr(event, "output") and event.output:
                val = str(event.output)
                trace_events.append({"author": "expense_agent", "content": {"parts": [{"text": val}]}})
                final_response = val

        generated_cases.append({
            "eval_case_id": case_id,
            "prompt": case["prompt"],
            "response": {"role": "model", "parts": [{"text": final_response or ""}]},
            "agent_data": {
                "turns": [
                    {
                        "turn_index": 0,
                        "events": trace_events
                    }
                ]
            }
        })
        
    os.makedirs("artifacts/traces", exist_ok=True)
    with open("artifacts/traces/generated_traces.json", "w") as f:
        json.dump({"eval_cases": generated_cases}, f, indent=2)
        
    print("Traces saved to artifacts/traces/generated_traces.json")

if __name__ == "__main__":
    asyncio.run(main())
