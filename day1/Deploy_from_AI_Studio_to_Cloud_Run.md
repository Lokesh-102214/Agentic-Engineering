# Deploy from AI Studio to Cloud Run

This documentation provides a simple guide to building a web application in Google AI Studio using "vibe coding", testing it, and deploying it to Google Cloud Run.

## 1. Requirements

Before you begin, ensure you have the following requirements met:
- A Google Account.
- Access to **Google AI Studio**.
- A **Google Cloud Project** with billing enabled.
- The **Google Cloud SDK (gcloud CLI)** installed on your local machine.
- Basic knowledge of HTML, CSS, JavaScript, and Node.js/Python (depending on the generated code).
- Docker installed locally (if testing containerization before deployment).

## 2. Build a Simple Web App in Google AI Studio (Vibe Coding)

"Vibe coding" refers to using natural language prompts to have an AI generate the application code for you, iterating on the "vibe" or feel of the app until it meets your expectations.

1. **Open Google AI Studio**: Navigate to [Google AI Studio](https://aistudio.google.com/).
2. **Create a New Prompt**: Start a new chat or freeform prompt.
3. **Describe the App**: Use natural language to describe the web application you want to build. 
   - *Example Prompt*: "Write a simple Node.js web application using Express that serves a colorful, modern landing page for a fictional AI startup. Include HTML, CSS, and the server code."
4. **Iterate**: Review the generated code. If the design or functionality isn't quite right, ask the AI to tweak it (e.g., "Make the button bigger and use a dark theme").
5. **Extract the Code**: Copy the generated code into appropriate files on your local machine (e.g., `server.js`, `index.html`, `package.json`).

## 3. Test the Application Locally

Before deploying, you must ensure the application works exactly as expected on your local machine.

1. **Initialize the Project**:
   If using Node.js, run the following commands in your project directory:
   ```bash
   npm init -y
   npm install express
   ```
2. **Run the Server**:
   Start your application.
   ```bash
   node server.js
   ```
3. **Verify**:
   Open a web browser and navigate to `http://localhost:3000` (or whatever port your app uses). Verify that the page loads correctly and all functionalities work as expected.

## 4. Deploy the Application to Cloud Run

Google Cloud Run allows you to deploy scalable containerized applications on a fully managed serverless platform. The easiest way to deploy from local source code is using Cloud Run's source-based deployment.

1. **Authenticate with Google Cloud**:
   Open your terminal and run:
   ```bash
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   ```
2. **Deploy to Cloud Run**:
   In the root directory of your project (where your code is located), run the following command. Cloud Run will automatically build the container for you using Buildpacks.
   ```bash
   gcloud run deploy my-ai-webapp \
     --source . \
     --region us-central1 \
     --allow-unauthenticated
   ```
   - `--source .`: Tells Cloud Run to build the container directly from your local source code.
   - `--region`: Select a region close to your users (e.g., `us-central1`).
   - `--allow-unauthenticated`: Makes the web app publicly accessible.
3. **Access Your App**:
   Once the deployment is complete, the CLI will output a **Service URL**. Click this URL to view your newly deployed web application live on the internet!
