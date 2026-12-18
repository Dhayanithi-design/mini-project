# Library Catalogue Search Assistant

## Problem and Dataset Source
Students struggle to find suitable library books with exact keywords. This app accepts plain-language requests.
The dataset is synthetic (120 books), created by `generate_data.py`.

## AI Workflow and Prompts
1. AI turns the request into filters.
2. Python checks them and pandas searches the CSV.
3. AI writes a reason for the top 10 matches.
4. If nothing matches, AI suggests related subjects, which Python verifies.

Prompts are in `prompts/prompts.md`.

## Model Used
`openai/gpt-oss-20b` through the Groq API.

## Test Results
See `test-log.md`. Passed: __ / 12

## Improvement and Re-test
Change tried:

Before:

After:

## Responsible AI Checks
- Availability is read only from the CSV.
- The full CSV is never sent to the AI.
- AI subjects, levels and book IDs are verified in Python.
- The table lists only books from the CSV.
- AI reasons may be wrong, so review them.
- Only synthetic or public data is used. Do not type personal details in requests.

## Live App Link
(add after deployment)
