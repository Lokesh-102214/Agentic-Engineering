## The Usecase: Corporate Expense Management

Processing employee expense reports is a major administrative bottleneck. Managers are flooded with low-value, routine items (like coffee or office supplies) that could easily be automated, while high-value expenses (like flights or hardware) require careful risk reviews and manual authorization.

In this codelab, you will build an event-driven **ambient expense agent** that acts as an automated triage queue. It processes incoming expense report submissions (simulated as Pub/Sub messages) and routes them based on the transaction value:

-   **Low-value expenses (Under $100)**: Auto-approved instantly by deterministic python code (bypassing the cost and latency of LLM calls).
-   **High-value expenses ($100 or more)**: Routed through a pre-LLM security screen, analyzed for compliance risks by a Gemini LLM, and then **paused for human review**.

![sequenceDiagram](https://codelabs.developers.google.com/static/vibecode-ambient-expense-agent/image.png)

## What you'll do

-   Configure [**Antigravity**](https://antigravity.google/docs/home) on your machine and load the [**ADK**](https://adk.dev/) skills.
-   Initialize an ADK project structure.
-   Build a stateful, graph-based ADK 2.0 expense workflow by prompting.
-   Add a mock **security screen** that redacts PII and short-circuits prompt-injection attacks _before the LLM runs it_.
-   Test your workflow in the interactive **ADK Playground** to observe the Human-in-the-Loop decision flow.
-   Make the agent **ambient** so event triggers drive it.
-   **Evaluate** the agent with [**Agents CLI**](https://github.com/google/agents-cli) using **LLM-as-judge metrics** (powered by the [**google-agents-cli-eval**](https://www.skills.sh/google/agents-cli/google-agents-cli-eval) skill).

## What you'll need

-   A terminal with **Python 3.11+** and [**uv**](https://github.com/astral-sh/uv).
-   **Antigravity** installed on your machine — see the [official website](https://antigravity.google/docs/home).
-   Either a [**Google AI Studio API key**](https://aistudio.google.com/app/apikey) or a **Google Cloud project**.

**How to read the prompts.** Each build step gives you a **prompt** to paste into the Antigravity chat. These are a starting point, so feel free to phrase them in your own words.

## [3\. Configure your project](https://codelabs.developers.google.com/vibecode-ambient-expense-agent#2)

Now, set up your local working directory, open it in the IDE, and configure your authentication credentials.

## 1\. Create the project scaffolding

👉 Copy-paste the following prompt to Antigravity:

```text
Create a new directory called "ambient-expense-agent", initialize it with the ADKstarter template and tell me when it is ready.
```

Antigravity will create a new folder named `ambient-expense-agent` and populate it with the standard ADK directory structure (including `pyproject.toml`, `README.md`, and an initial agent directory).

## 2\. Open the project folder

Once the project is scaffolded, switch to Antigravity IDE (if needed) and open the newly created folder by clicking **"Open Folder"** and selecting the `ambient-expense-agent` directory.

## 3\. Set up credentials and graph API

👉 Copy-paste the following prompt to Antigravity:

```text
Load your adk-cheatsheet, adk-scaffold, and google-agents-cli-workflow skills andconfirm they're active. For this project we use ADK 2.0 (google-adk>=2.0.0a0), souse the new graph Workflow API (function nodes, edges, and RequestInput for thehuman-in-the-loop step), not the 1.x SequentialAgent / LlmAgent style. Then set uplocal authentication in a .env file — I'll use either a Google AI Studio API keyor my own Google Cloud project; configure whichever applies and tellme if there's a gcloud command I need to run and also where to obtain the API keys from.
```

Antigravity will confirm that the ADK 2.0 graph workflow skills are loaded. It will generate a `.env` template file and provide instructions on how to obtain your Google AI Studio API key (or run `gcloud auth application-default login` for Google Cloud).

**Note:** Remember to copy your API key and save it in the generated `.env` file before proceeding.

## [4\. Build the stateful graph core](https://codelabs.developers.google.com/vibecode-ambient-expense-agent#3)

We'll design the agent as an **ADK 2.0 Workflow**, a graph of nodes connected by edges. Business rules (the $100 threshold) live in **code**; only genuinely ambiguous cases reach the LLM.

The routing rules:

-   **< $100** → `auto_approve` (a plain function node, no LLM).
-   **\>= $100** → an LLM `review_agent` analyzes risk, then a human-in-the-loop node pauses the workflow for a human via ADK 2.0's `RequestInput`.

**Important:** As you follow the steps, read the LLM responses closely, as they detail exactly how the code is structured and run.

👉 Copy-paste the following prompt to Antigravity:

```text
I'm building an ambient expense-approval agent as an ADK 2.0 graph workflow — usethe new Workflow graph API (function nodes wired together by edges, withRequestInput for the human-in-the-loop step), not the 1.x SequentialAgent /LlmAgent style.Here's the behavior I want:An expense report arrives as a JSON event — thedetails sit under a "data" key that might be base64-encoded (real Pub/Sub) orplain JSON (local testing). The agent pulls out the expense (amount, submitter,category, description, date), then applies one rule:  - Under $100 → auto-approve instantly, no LLM involved.  - $100 or more → an LLM reviews it for risk factors and raises an alert, then    the workflow pauses for a human to approve or reject; once they decide,    record the outcome.Keep the dollar threshold and the routing in python code — the model is only therefor the risk judgment. Put the threshold and the model (gemini-3.1-flash-lite)in a config, and the agent under expense_agent/.  Then walk me through the graphyou wired up step by step, highlighing the code I should be paying attention to.
```

## Expected Outcome

Antigravity will create or update `expense_agent/agent.py` and `expense_agent/config.py`. It will write a complete ADK 2.0 `Workflow` graph definition, defining the `auto_approve`, `review_agent`, and human-in-the-loop nodes. In the chat window, Antigravity will walk you through the generated code, highlighting how the $100 threshold logic routes execution between plain Python functions and the Gemini LLM.

## [4\. Build the stateful graph core](https://codelabs.developers.google.com/vibecode-ambient-expense-agent#3)

We'll design the agent as an **ADK 2.0 Workflow**, a graph of nodes connected by edges. Business rules (the $100 threshold) live in **code**; only genuinely ambiguous cases reach the LLM.

The routing rules:

-   **< $100** → `auto_approve` (a plain function node, no LLM).
-   **\>= $100** → an LLM `review_agent` analyzes risk, then a human-in-the-loop node pauses the workflow for a human via ADK 2.0's `RequestInput`.

**Important:** As you follow the steps, read the LLM responses closely, as they detail exactly how the code is structured and run.

👉 Copy-paste the following prompt to Antigravity:

```text
I'm building an ambient expense-approval agent as an ADK 2.0 graph workflow — usethe new Workflow graph API (function nodes wired together by edges, withRequestInput for the human-in-the-loop step), not the 1.x SequentialAgent /LlmAgent style.Here's the behavior I want:An expense report arrives as a JSON event — thedetails sit under a "data" key that might be base64-encoded (real Pub/Sub) orplain JSON (local testing). The agent pulls out the expense (amount, submitter,category, description, date), then applies one rule:  - Under $100 → auto-approve instantly, no LLM involved.  - $100 or more → an LLM reviews it for risk factors and raises an alert, then    the workflow pauses for a human to approve or reject; once they decide,    record the outcome.Keep the dollar threshold and the routing in python code — the model is only therefor the risk judgment. Put the threshold and the model (gemini-3.1-flash-lite)in a config, and the agent under expense_agent/.  Then walk me through the graphyou wired up step by step, highlighing the code I should be paying attention to.
```

## Expected Outcome

Antigravity will create or update `expense_agent/agent.py` and `expense_agent/config.py`. It will write a complete ADK 2.0 `Workflow` graph definition, defining the `auto_approve`, `review_agent`, and human-in-the-loop nodes. In the chat window, Antigravity will walk you through the generated code, highlighting how the $100 threshold logic routes execution between plain Python functions and the Gemini LLM.

## [6\. Test in the ADK Playground](https://codelabs.developers.google.com/vibecode-ambient-expense-agent#5)

Before making the agent ambient, let's verify the workflow logic interactively using the ADK Playground.

👉 Copy-paste the following prompt to Antigravity:

```text
Give me a Makefile (install, open the playground) and a pyproject.toml so Ican run everything locally on ADK 2.0. Install dependencies, then run"make playground" in the background to launch the UI. Once the playground isrunning, send the following test expense payload to verify the workflow:{"amount": 150.0, "submitter": "alice@company.com", "category": "software", "description": "IDE License", "date": "2026-06-06"}Explain how I can check the UI to observe the human-in-the-loop flow.
```

## Expected Outcome

Antigravity will generate a `Makefile` and ensure `pyproject.toml` has the correct dependencies. It will execute `make playground` in the background to start the local developer UI, and then automatically submit the test expense payload.

## Steps to Verify in the Playground

**Troubleshooting Tip:** If you don't see an active session, prompt Antigravity with your issue to help troubleshoot.

1.  Open the local web interface URL printed in the terminal (usually `http://localhost:8080/dev-ui/`) and select your agent folder from the drop-down menu.
2.  **Observe the flow:** Because Antigravity already sent the test payload, you will see the active session where graph execution started, invoked the LLM for a risk review, and paused at the human-in-the-loop step with an input form displayed in the UI.
3.  Click **Approve** or **Reject** in the UI, and verify that the workflow successfully completes and logs the final decision.

## [7\. Make it ambient](https://codelabs.developers.google.com/vibecode-ambient-expense-agent#6)

## What is an ambient agent?

An **ambient agent** is an asynchronous, event-driven AI agent that operates in the background without a direct user interface (like a chat window). Instead of waiting for a person to type a prompt, an ambient agent listens for system events or triggers (such as Pub/Sub messages, Cloud Storage file uploads, or database changes), runs its workflow independently, and delivers its results to downstream services or notification channels.

Right now, your workflow is driven by interactive chat. To make it **ambient**, we put it behind an ADK **trigger endpoint** so a Pub/Sub or Eventarc message starts it automatically.

## How ADK Handles Ambient Triggers

To expose your workflow to incoming events, you mount your ADK agent within a FastAPI application. Once mounted, ADK automatically provides built-in event endpoints, such as **`/apps/expense_agent/trigger/pubsub`**.

When a Pub/Sub push message arrives at this endpoint, ADK automatically manages the underlying event mechanics for you (see the [Ambient Agents guide](https://adk.dev/runtime/ambient-agents/)):

-   **Automatic Decoding:** It Base64-decodes the incoming Pub/Sub message payload into a normalized JSON structure:
    
    ```json
    { "data": <decoded expense payload>, "attributes": { "source": "..." } }
    ```
    
-   **Session Isolation:** It creates a dedicated, fresh workflow session for every incoming event.
-   **Session Tracking:** It automatically assigns the Pub/Sub subscription name as the session's `userId`. You will use this ID later to look up and manage paused sessions during local testing.

To enable this, we will create a FastAPI entry point (`expense_agent/fast_api_app.py`) that mounts our ADK workflow and serves these trigger endpoints.

👉 Copy-paste the following prompt to Antigravity:

```text
Make this agent ambient so events drive it instead of a chat. Stand it up as alocal web service that accepts Pub/Sub trigger messages and feeds each one intothe workflow, serving on port 8080. One gotcha to handle: Pub/Sub sends afully-qualified subscription path, so normalize it down to a short name to keepsession records readable. Verify the existing pyproject.toml to ensure fastapi is configured, and tell me how to run the makefile.Follow this concise developer checklist for the app implementation:- Telemetry: Set otel_to_cloud=False- Logging: Use standard Python logging for console logs.Explain the changes you make.
```

## Expected Outcome

Antigravity will create `expense_agent/fast_api_app.py` to serve as the event-driven entry point. It will configure FastAPI to listen on port 8080, decode incoming base64 Pub/Sub payloads, and instantiate ADK workflow sessions. Antigravity will also update your `Makefile` with a target to run the FastAPI server.