## [2\. Set up your Google Cloud Environment](https://codelabs.developers.google.com/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud#1)

Before deploying, you must configure your Google Cloud project and enable the necessary APIs.

👉 Prompt Antigravity:

```text
Help me set up my Google Cloud environment. Connect to my project`YOUR_PROJECT_ID` in the global region, authenticate, and enable the necessarygenerative platform APIs (aiplatform.googleapis.com, cloudtrace.googleapis.com,cloudbuild.googleapis.com, agentregistry.googleapis.com).
```

When Antigravity executes this prompt, it will propose and run the necessary `gcloud` terminal commands to configure your project and enable the services. During the authentication step, Antigravity will display an authorization URL in the terminal. Click the link to sign in via your web browser and grant access. Once you complete the browser sign-in, Antigravity will resume execution to set your project environment variables and enable the required APIs.

Note: If this is a new project, gcloud may prompt you to enable the Service Usage API first. Follow the link provided in the terminal to enable it in the Cloud console if requested.


## [5\. Prepare for Production Deployment](https://codelabs.developers.google.com/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud#4)

[Agent Runtime](https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/runtime) is a fully managed Google Cloud service that lets you deploy, manage, and scale AI agents in production. Agent Runtime handles the operational complexities of hosting, offering a stateful environment with features like session management, long-term memory, and secure code execution sandboxes.

## Why Deploy to Agent Runtime?

When building agents locally with Antigravity, your agent runs on your local machine against `localhost`. While great for rapid prototyping, local agents stop running the moment you close your laptop.

Deploying your agent to Agent Runtime moves your workflow into a fully managed, always-on Google Cloud environment. This establishes a secure, live backend endpoint that remains active 24/7. In the next codelab, you will build a web frontend that connects directly to this cloud endpoint, giving your agent a public URL.

Furthermore, Agent Runtime provides dedicated infrastructure optimized specifically for AI agents—offering built-in capabilities such as:

-   **Managed Stateful Execution:** Built-in session management and long-term memory persistence across conversational turns.
-   **Secure Sandboxing:** Safely executes dynamic tool calls and agent-generated code in isolated environments.
-   **Enterprise Observability:** Out-of-the-box telemetry streaming directly to Cloud Trace and Cloud Logging.

To host your agent on Agent Runtime, you must enhance your local project directory with production descriptors, schemas, and endpoint wrappers.

👉 Prompt Antigravity:

```text
Scaffold the production deployment files for Agent Runtime.
```

When Antigravity executes this prompt, it runs `agents-cli scaffold enhance --deployment-target agent_runtime --yes` in your project root. This command scans your directory and automatically generates:

-   `app/agent_runtime_app.py`: The production-grade service wrapper.
-   `deployment_metadata.json`: The layout schema used by Agent Runtime to spin up resources.

Your core agent logic in `app/agent.py` remains completely untouched and preserved.


## [6\. Packaging and Local Verification](https://codelabs.developers.google.com/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud#5)

Before initiating a cloud upload, lock your packages and run a local dry-run to identify potential dependency conflicts.

👉 Prompt Antigravity:

```text
Lock my python dependencies and run a dry-run deployment to check for anyconfiguration or dependency issues.
```

When Antigravity executes this prompt, it first runs `uv lock` in the terminal to generate a deterministic lockfile, ensuring consistent library versions in the cloud. It then executes `agents-cli deploy --dry-run` to verify configuration validity and preview the deployment steps without provisioning cloud resources. You can review the dry-run output in the terminal to confirm all files and settings are correct


## [7\. Deploy to Agent Runtime](https://codelabs.developers.google.com/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud#6)

Deploy your Ambient Expense Agent to Agent Runtime.

👉 Prompt Antigravity:

```text
Deploy this agent to Agent Runtime.
```

When Antigravity executes this prompt, it activates the `google-agents-cli-deploy` skill and runs `agents-cli deploy --project YOUR_PROJECT_ID --region us-west1`. The packaging, upload, and Agent Runtime provisioning process typically takes **5–10 minutes**. Antigravity will monitor the deployment progress in the terminal, and once completed, it displays your live endpoint URL.

💡 **Pro Tip (Manage Timeout Windows):** If you prefer not to lock up your terminal during long deployments, you can instruct Antigravity to use the `--no-wait` flag to start the deployment asynchronously, and check progress later using `agents-cli deploy --status`.

If you have issues deploying your agent, consider using a different region. The [Google Cloud Region Picker tool](https://cloud.withgoogle.com/region-picker/) can help you determine the best region for your project based on latency, price, and carbon footprint.


## [8\. Test your Agent](https://codelabs.developers.google.com/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud#7)

Once your agent is deployed, you can verify that it automatically approves small expenses, and properly flags for a human-in-the-loop verification for larger expenses.

👉 Prompt Antigravity to verify the live deployed engine:

```text
Test my deployed Agent Runtime engine with two test cases: first a standardmeal expense of $50 to verify automatic approval, and second, a client dinnerexpense of $150 to verify that the human-in-the-loop pause is triggered.
```

**Note:** When Antigravity runs this test prompt against your live endpoint, if it encounters any deployment or execution errors, it will automatically attempt to debug the issue, apply the necessary code fixes, and redeploy the agent for you.

Alternatively, you can test your agent manually using the [Cloud Console Playground preview](https://console.cloud.google.com/agent-platform/deployments). To open the Playground:

1.  In the Google Cloud Console, use the navigation menu to select **Agent Platform** > **Deployments**.
2.  Select your deployed agent from the deployments list.
3.  Click the **Playground** button to open the interactive test chat interface.

👉 **To test the Auto-Approval(<$100)**, paste the following JSON payload into the chat box:

```json
{"data": {"amount": 50.0, "submitter": "user@example.com", "category": "meals", "description": "Lunch", "date": "2026-06-04"}}
```

You should receive a JSON response showing the output of the `auto_approve` node with status "approved".

![JSON response showing auto-approval of $50 expense.](https://codelabs.developers.google.com/static/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud/img/a23afce3888c7503.png)

👉 **To test the Human-in-the-Loop (HITL) flow**, paste the following JSON payload.

```
{"data": {"amount": 150.0, "submitter": "user@example.com", "category": "meals", "description": "Client dinner", "date": "2026-06-04"}}
```

This will trigger the review\_agent, emit the warning alert, and then pause execution, yielding a `RequestInput` (Human-in-the-loop) asking for approval.

![JSON response requesting more info for $150 expense.](https://codelabs.developers.google.com/static/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud/img/de22644fd583c1cb.png)


## [9\. Monitor and Observe your Production Agent](https://codelabs.developers.google.com/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud#8)

With Agent Runtime, telemetry is automatically wired. Every interaction, model call, and tool execution streams real-time logs and spans to your project.

1.  **Inspect Traces**: Open the [Cloud Trace Console](https://console.cloud.google.com/traces) to audit live transaction maps, model latencies, and tool execution steps.
2.  **Audit Logs**: Use [Cloud Logging](https://console.cloud.google.com/logs) to inspect real-time standard output and diagnostic stack traces.

![Cloud Logging console showing $50 approved expense.](https://codelabs.developers.google.com/static/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud/img/63ce8452b91239a2.png)

3.  **Aggregate Analytics**: If the `--bq-analytics` flag was enabled during scaffolding, query your logs inside BigQuery using SQL to view approval ratios and conversational turn trends.

The following SQL query provides an example for calculating approval ratios. You can prompt Antigravity to customize this query for your specific project and BigQuery dataset:

```sql
SELECT  COUNTIF(REGEXP_CONTAINS(response_text, r'(?i)approved')) AS approved_count,  COUNTIF(REGEXP_CONTAINS(response_text, r'(?i)rejected')) AS rejected_count,  COUNT(1) AS total_processed,  SAFE_DIVIDE(COUNTIF(REGEXP_CONTAINS(response_text, r'(?i)approved')), COUNT(1)) AS approval_ratioFROM  `[YOUR_PROJECT_ID].[YOUR_DATASET_ID].v_agent_response`WHERE  agent = 'expense_processor';
```
## [10\. (Optional) Verify Registration in Agent Registry](https://codelabs.developers.google.com/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud#9)

To allow other services, developers, or agents in your organization to safely discover and consume your expense agent, it must be registered in the enterprise [**Agent Registry**](https://docs.cloud.google.com/agent-registry/overview) (Gemini Enterprise).

Because you deployed your agent to Agent Runtime, it is automatically registered in the Agent Registry. Any future updates or deletions of your agent in Agent Runtime will automatically sync to the Agent Registry as well.

👉 Prompt Antigravity to verify your agent's automatic registration:

```text
Verify that my deployed expense agent is automatically registered in the GeminiEnterprise Agent Registry.
```

When Antigravity executes this prompt, it runs `agents-cli publish gemini-enterprise --list` in the terminal. This queries the Agent Registry and lists all registered Gemini Enterprise agents in your project, allowing you to confirm that your Ambient Expense Agent is active and discoverable across your organization.