# Implementation Plan - Email Reporting Feature

The user wants to receive a consolidated report (AI Analysis + Job Links) via email.

## User Review Required

> [!IMPORTANT]
> To send emails, the agent will use **Gmail SMTP**.
> The user needs to provide a GMAIL address and an **App Password** in the `.env` file (`EMAIL_USER`, `EMAIL_PASS`).

## Proposed Changes

### 1. Final Report Consolidation

- Update `JobAgent` to create a `generate_final_report` method.
- This will combine the existing AI Insight report with a structured list of top matches (Title, Company, Link, Match Score).

### 2. Email Functionality

- Implement a helper function `send_email(receiver, subject, body)` using `smtplib` and `email.mime`.

### 3. UI Update

- Add a text input for the user's email address in the results area.
- Add a "📧 이메일로 보고서 받기" button.
- Show success/error messages upon sending.

## Verification Plan

### Manual Verification

1. Run the app.
2. Complete an analysis.
3. Enter a recipient email.
4. Click the send button.
5. Verify received email content and formatting.
