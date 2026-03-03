# Implementation Plan - Educational Agent Refactoring

The goal is to refactor the code so that students can clearly see the "Agentic" architecture.

## Proposed Changes

### 1. Naming Convention Refactoring

- Rename `fetch_wanted_jobs` -> `tool_search_wanted`.
- Rename `fetch_incruit_jobs` -> `tool_search_incruit`.
- Rename `reason` -> `engine_reasoning_and_matching`.
- Rename `generate_report` -> `tool_generate_market_report`.
- Rename `generate_final_report` -> `execute_final_report_assembly`.

### 2. Code Structure & Comments

- Organize `JobAgent` methods into logical sections:
  - **AGENT TOOLS**: Methods that interact with external data (Wanted, Incruit).
  - **REASONING ENGINE**: Methods that process logic/LLM.
  - **EXECUTIVE ACTIONS**: Methods that finalize outputs for the user.
- Add comments following the **ReAct (Reason + Act)** pattern:
  - `# Thought:` Explaining why the agent does this.
  - `# Action:` Invoking a specific tool.
  - `# Observation:` Handling the results.

### 3. Documentation

- Add comprehensive docstrings to each "Tool" explaining its input, output, and purpose in an Agentic system.

## Verification Plan

### Manual Verification

1. Review the source code of `tmp.py`.
2. Check if the structure is intuitive for a student to learn about AI Agents.
3. Ensure the Streamlit app still functions correctly after renaming.
