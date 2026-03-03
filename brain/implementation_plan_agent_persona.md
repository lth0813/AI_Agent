# Implementation Plan - Agent Persona UI

The goal is to make the application feel like an autonomous agent is using tools to complete the task, rather than just a linear process.

## Proposed Changes

### 1. JobAgent Logger

- Add a `logs` list to the `JobAgent` class.
- Add a `log_action(type, message)` method.
- Update `fetch_*`, `reason`, and `generate_report` methods to log their "Thought" and "Tool Call" activities.

### 2. Streamlit UI: Agent Console

- Replace or enhance the simple progress bar with a dynamic "Agent Console" using `st.status` or a scrollable log area.
- Use distinct icons for different tool types (e.g., 🔍 for Search, 🧠 for Reasoning, 📧 for Email).
- Ensure logs are displayed in real-time as the agent works.

### 3. Phrasing Update

- Update UI text to be more active. "Initializing Agent...", "Calling WantedAPI_Tool...", "Starting Thinking Process...".

## Verification Plan

### Manual Verification

1. Run the app.
2. Start an analysis.
3. Observe the "Agent Console" to see if it provides a sense of "Tool Usage".
4. Verify that the phrasing feels like an active AI agent.
