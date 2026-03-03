# Implementation Plan - Improving Report Format

The user wants a more structured and visually appealing career report. I will update the job analysis and report generation logic to provide specific counts for regions and experience levels.

## Proposed Changes

### Job Agent Logic

#### [MODIFY] [tmp.py](file:///c:/Users/User/Desktop/AI_Agent/tmp.py)

- Update `JobAgent.reason` to include an `experience_type` field in the AI analysis (e.g., "신입", "경력", "경력무관").
- Update `JobAgent.generate_report` to:
  - Aggregate regional counts for all found jobs.
  - Calculate the count and ratio of newcomer vs. experienced roles.
  - formatting the final report string using the user's requested template.

## Verification Plan

### Manual Verification

1. Run the Streamlit app: `streamlit run tmp.py`
2. Perform a search with specific keywords (e.g., "Python").
3. Verify that the "AI 커리어 맞춤 보고서" section follows the new format:
   - Total count displayed correctly.
   - Regional breakdown listed clearly.
   - Newcomer/Experience ratio/counts included.
   - Final advice section present.
