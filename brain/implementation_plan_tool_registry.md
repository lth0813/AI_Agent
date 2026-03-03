# Implementation Plan - Tool Registry Pattern

The goal is to transition from hard-coded tool calls to a "Tool Registry" pattern, common in frameworks like LangChain or OpenAI's tool-calling.

## Proposed Changes

### 1. Tool Registry Definition

- In `JobAgent.__init__`, create a `self.tools` dictionary.
- Each key will be a tool name (e.g., `"search_wanted"`).
- Each value will be a dictionary: `{"func": self.tool_search_wanted, "description": "원티드 채용 공고 검색 도구"}`.

### 2. Tool Dispatcher

- Add a method `execute_tool(self, tool_name, *args, **kwargs)`.
- This method will log the activity and call the registered function.

### 3. Usage in App

- Update the Streamlit UI logic to iterate through available tools or call them via name.
- Example: `agent.execute_tool("search_wanted")`.

### 4. Educational Polish

- Add comments explaining why this "Toolbox" approach is used in modern AI systems (extensibility, autonomous selection).

## Verification Plan

### Manual Verification

1. Review code to ensure the `tools` list is easily identifiable.
2. Run the app and ensure all tools (Wanted, Incruit, Report) are still functional.
3. Check the "Agent Console" logs to see if the registry-based calls look correct.
