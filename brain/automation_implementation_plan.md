# Automation of AI Job Agent

This plan outlines the steps to automate the AI Job Agent so it runs daily at 9 AM and sends a report to a specified email address using Windows Task Scheduler.

## Proposed Changes

### Configuration

#### [MODIFY] [.env](file:///c:/Users/lth08/Desktop/AI_Agent/.env)
- Add `RECIPIENT_EMAIL` to specify where the daily report should be sent.

### Backend

#### [MODIFY] [main.py](file:///c:/Users/lth08/Desktop/AI_Agent/main.py)
- Refactor `JobAgent` to handle report assembly without relying on `st.session_state` when running in headless mode.

#### [NEW] [automate_agent.py](file:///c:/Users/lth08/Desktop/AI_Agent/automate_agent.py)
- A new script that:
    1. Loads environment variables.
    2. Initializes `JobAgent` with "전체 (IT)" preferences.
    3. Executes search, reasoning, and report generation tools.
    4. Sends the final report to the email address set in `.env`.

### Deployment

#### [NEW] [run_agent.bat](file:///c:/Users/lth08/Desktop/AI_Agent/run_agent.bat)
- A batch file to run the `automate_agent.py` script. This file will be triggered by Windows Task Scheduler.

## Windows Task Scheduler Setup

I will provide a guide to the user on how to:
1. Open Task Scheduler.
2. Create a basic task named "Daily AI Job Agent".
3. Set the trigger to daily at 9:00 AM.
4. Set the action to "Start a program" and point to `run_agent.bat`.

## Verification Plan

### Automated Execution Test
- Manually run `python automate_agent.py` to verify the entire flow from search to email delivery.

### Configuration Check
- Verify that `RECIPIENT_EMAIL` is correctly read from `.env`.
