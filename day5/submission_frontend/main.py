import os
import json
import asyncio
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from google.cloud import aiplatform_v1beta1
from google.adk.sessions.vertex_ai_session_service import VertexAiSessionService

project_id = os.environ.get("GOOGLE_CLOUD_PROJECT", "our-campus-455120-d6")
agent_runtime_id = os.environ.get("AGENT_RUNTIME_ID")
if not agent_runtime_id:
    agent_runtime_id = f"projects/{project_id}/locations/us-east1/reasoningEngines/YOUR_ENGINE_ID"

app = FastAPI(title="Manager Dashboard")

session_service = VertexAiSessionService(
    project=project_id,
    agent_engine_id=agent_runtime_id,
    location="us-east1"
)

try:
    execution_client = aiplatform_v1beta1.ReasoningEngineExecutionServiceAsyncClient()
except Exception as e:
    execution_client = None

class ActionRequest(BaseModel):
    interrupt_id: str
    approved: bool

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Manager Dashboard</title>
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600&display=swap" rel="stylesheet">
        <style>
            :root {
                --bg-color: #0b0f19;
                --card-bg: rgba(255, 255, 255, 0.05);
                --card-border: rgba(255, 255, 255, 0.1);
                --text-main: #f1f5f9;
                --text-muted: #94a3b8;
                --accent: #3b82f6;
                --success: #10b981;
                --danger: #ef4444;
            }
            body {
                margin: 0;
                font-family: 'Outfit', sans-serif;
                background-color: var(--bg-color);
                color: var(--text-main);
                min-height: 100vh;
                overflow-x: hidden;
            }
            body::before {
                content: '';
                position: fixed;
                top: -50%; left: -50%; width: 200%; height: 200%;
                background: radial-gradient(circle at 50% 50%, rgba(59, 130, 246, 0.15), transparent 40%),
                            radial-gradient(circle at 80% 20%, rgba(139, 92, 246, 0.15), transparent 30%);
                z-index: -1;
                pointer-events: none;
            }
            header {
                padding: 2rem 5%;
                border-bottom: 1px solid var(--card-border);
                background: rgba(11, 15, 25, 0.6);
                backdrop-filter: blur(12px);
                position: sticky;
                top: 0;
                z-index: 10;
            }
            h1 {
                margin: 0;
                font-size: 2rem;
                font-weight: 600;
                letter-spacing: -0.02em;
            }
            .container {
                padding: 3rem 5%;
                max-width: 1200px;
                margin: 0 auto;
            }
            .grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
                gap: 1.5rem;
            }
            .card {
                background: var(--card-bg);
                border: 1px solid var(--card-border);
                border-radius: 16px;
                padding: 1.5rem;
                backdrop-filter: blur(16px);
                box-shadow: 0 4px 30px rgba(0, 0, 0, 0.1);
                transition: transform 0.2s, box-shadow 0.2s;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
            }
            .card:hover {
                transform: translateY(-5px);
                box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
                border-color: rgba(255, 255, 255, 0.2);
            }
            .card-header {
                font-size: 0.9rem;
                color: var(--text-muted);
                margin-bottom: 1rem;
                display: flex;
                justify-content: space-between;
            }
            .card-title {
                font-size: 1.25rem;
                font-weight: 600;
                margin-bottom: 1.5rem;
                line-height: 1.4;
            }
            .btn-group {
                display: flex;
                gap: 0.75rem;
            }
            .btn {
                flex: 1;
                padding: 0.75rem;
                border: none;
                border-radius: 8px;
                font-family: inherit;
                font-weight: 600;
                cursor: pointer;
                transition: background-color 0.2s, transform 0.1s;
                display: flex;
                align-items: center;
                justify-content: center;
                gap: 0.5rem;
                font-size: 0.95rem;
            }
            .btn:active {
                transform: scale(0.98);
            }
            .btn-approve {
                background: rgba(16, 185, 129, 0.2);
                color: var(--success);
                border: 1px solid rgba(16, 185, 129, 0.3);
            }
            .btn-approve:hover { background: rgba(16, 185, 129, 0.3); }
            
            .btn-reject {
                background: rgba(239, 68, 68, 0.2);
                color: var(--danger);
                border: 1px solid rgba(239, 68, 68, 0.3);
            }
            .btn-reject:hover { background: rgba(239, 68, 68, 0.3); }
            
            .spinner {
                width: 16px;
                height: 16px;
                border: 2px solid transparent;
                border-top-color: currentColor;
                border-right-color: currentColor;
                border-radius: 50%;
                animation: spin 0.6s linear infinite;
                display: none;
            }
            .btn.loading .spinner { display: block; }
            .btn.loading span { display: none; }
            @keyframes spin { to { transform: rotate(360deg); } }

            .modal-backdrop {
                position: fixed;
                top: 0; left: 0; width: 100%; height: 100%;
                background: rgba(0,0,0,0.5);
                backdrop-filter: blur(5px);
                z-index: 100;
                display: none;
                opacity: 0;
                transition: opacity 0.3s;
            }
            .modal-backdrop.show {
                display: block;
                opacity: 1;
            }
            .modal {
                position: fixed;
                top: 50%; left: 50%;
                transform: translate(-50%, -50%) scale(0.95);
                background: var(--bg-color);
                border: 1px solid var(--card-border);
                border-radius: 16px;
                padding: 2rem;
                width: 90%; max-width: 500px;
                z-index: 101;
                display: none;
                opacity: 0;
                transition: all 0.3s;
                box-shadow: 0 20px 60px rgba(0,0,0,0.5);
            }
            .modal.show {
                display: block;
                opacity: 1;
                transform: translate(-50%, -50%) scale(1);
            }
            .modal h2 { margin-top: 0; }
            .modal pre {
                background: rgba(255,255,255,0.05);
                padding: 1rem;
                border-radius: 8px;
                overflow-x: auto;
                color: #a78bfa;
            }
            .close-btn {
                margin-top: 1.5rem;
                background: var(--card-border);
                color: white;
                padding: 0.75rem 1.5rem;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                float: right;
            }
            
            .empty-state {
                grid-column: 1 / -1;
                text-align: center;
                padding: 4rem;
                color: var(--text-muted);
            }
        </style>
    </head>
    <body>
        <header>
            <h1>Manager Dashboard</h1>
        </header>
        <div class="container">
            <div id="loading" class="empty-state">
                <div class="spinner" style="display:inline-block; width:24px; height:24px; border-width:3px; margin-bottom:1rem;"></div>
                <div>Fetching pending approvals...</div>
            </div>
            <div id="grid" class="grid"></div>
        </div>

        <div class="modal-backdrop" id="backdrop"></div>
        <div class="modal" id="modal">
            <h2>Final Review Details</h2>
            <pre id="modal-content"></pre>
            <button class="close-btn" onclick="closeModal()">Close</button>
        </div>

        <script>
            async function fetchPending() {
                try {
                    const res = await fetch('/api/pending');
                    const data = await res.json();
                    document.getElementById('loading').style.display = 'none';
                    const grid = document.getElementById('grid');
                    grid.innerHTML = '';
                    
                    if (data.length === 0) {
                        grid.innerHTML = '<div class="empty-state">No pending approvals!</div>';
                        return;
                    }
                    
                    data.forEach(task => {
                        const card = document.createElement('div');
                        card.className = 'card';
                        card.innerHTML = `
                            <div>
                                <div class="card-header">
                                    <span>Session: ${task.session_id.substring(0,8)}...</span>
                                </div>
                                <div class="card-title">${task.message}</div>
                            </div>
                            <div class="btn-group">
                                <button class="btn btn-approve" onclick="handleAction(this, '${task.session_id}', '${task.interrupt_id}', true)">
                                    <div class="spinner"></div><span>Approve</span>
                                </button>
                                <button class="btn btn-reject" onclick="handleAction(this, '${task.session_id}', '${task.interrupt_id}', false)">
                                    <div class="spinner"></div><span>Reject</span>
                                </button>
                            </div>
                        `;
                        grid.appendChild(card);
                    });
                } catch(e) {
                    document.getElementById('loading').innerHTML = 'Error loading tasks.';
                }
            }

            async function handleAction(btn, sessionId, interruptId, approved) {
                btn.classList.add('loading');
                const siblings = btn.parentElement.querySelectorAll('.btn');
                siblings.forEach(b => b.disabled = true);

                try {
                    const res = await fetch(`/api/action/${sessionId}`, {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({interrupt_id: interruptId, approved: approved})
                    });
                    const result = await res.json();
                    
                    const modal = document.getElementById('modal');
                    const backdrop = document.getElementById('backdrop');
                    document.getElementById('modal-content').textContent = JSON.stringify(result, null, 2);
                    backdrop.classList.add('show');
                    setTimeout(() => modal.classList.add('show'), 10);
                    
                    btn.closest('.card').remove();
                    if(document.getElementById('grid').children.length === 0) {
                        document.getElementById('grid').innerHTML = '<div class="empty-state">No pending approvals!</div>';
                    }
                } catch(e) {
                    alert('Action failed');
                    btn.classList.remove('loading');
                    siblings.forEach(b => b.disabled = false);
                }
            }

            function closeModal() {
                const modal = document.getElementById('modal');
                const backdrop = document.getElementById('backdrop');
                modal.classList.remove('show');
                setTimeout(() => {
                    backdrop.classList.remove('show');
                }, 300);
            }

            fetchPending();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/api/pending")
async def get_pending():
    try:
        sessions_response = await session_service.list_sessions(app_name=agent_runtime_id)
    except Exception as e:
        return []

    pending_tasks = []
    
    for session in sessions_response.sessions:
        full_session = await session_service.get_session(
            app_name=agent_runtime_id, 
            user_id=session.user_id, 
            session_id=session.id
        )
        if not full_session:
            continue
            
        resolved = set()
        requests = {}
        
        for event in full_session.events:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.function_response and part.function_response.name == "adk_request_input":
                        resolved.add(part.function_response.id)
                    if part.function_call and part.function_call.name == "adk_request_input":
                        args = part.function_call.args or {}
                        args_dict = dict(args) if hasattr(args, "items") else args
                        interrupt_id = args_dict.get("interruptId")
                        message = args_dict.get("message", "Pending Approval")
                        requests[interrupt_id] = message

        for interrupt_id, message in requests.items():
            if interrupt_id not in resolved:
                pending_tasks.append({
                    "session_id": full_session.id,
                    "interrupt_id": interrupt_id,
                    "message": message,
                    "user_id": full_session.user_id,
                })
                
    return pending_tasks

@app.post("/api/action/{session_id}")
async def post_action(session_id: str, action: ActionRequest):
    if not execution_client:
        raise HTTPException(status_code=500, detail="Execution client not initialized")
        
    payload = {
        "role": "user",
        "parts": [{
            "function_response": {
                "id": action.interrupt_id,
                "name": "adk_request_input",
                "response": {"approved": action.approved}
            }
        }]
    }

    try:
        request = aiplatform_v1beta1.QueryReasoningEngineRequest(
            name=agent_runtime_id,
            input={"message": payload, "user_id": "default-user", "session_id": session_id}
        )
        response = await execution_client.query_reasoning_engine(request=request)
        
        return {
            "status": "success", 
            "response": dict(response.output) if hasattr(response, "output") else str(response)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
