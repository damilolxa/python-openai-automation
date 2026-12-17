# Python + OpenAI: Help Desk Automation

A Python script that sends a batch of inputs to an OpenAI model and saves every answer to a CSV. The example use is IT support: feed in a list of help desk tickets and get back a category, priority, one-line summary, and suggested first step for each one. Swap the prompt template and it writes knowledge base articles instead.

This is a clean rebuild of the "Interfacing AI with Python" work from my IT Operations training at FDM Group.

## How it works

1. Reads one input per line from a text file (blank lines and `#` comments are skipped).
2. Puts each input into a prompt template wherever `{input}` appears.
3. Calls the model with a system message and low temperature so answers stay consistent.
4. Retries failed requests with a growing wait (2s, 4s...) so one rate limit doesn't stop the batch.
5. Writes everything to a timestamped CSV in `outputs/`.

The API key comes from the `OPENAI_API_KEY` environment variable and is never written into the code.

## Run it

```bash
python3 -m venv venv && . venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY=your-key-here        # PowerShell: $env:OPENAI_API_KEY="your-key-here"

# Triage the sample tickets
python batch_prompts.py inputs/tickets.txt --template prompts/summarize_ticket.txt

# Write self-service KB articles for the same issues
python batch_prompts.py inputs/tickets.txt --template prompts/kb_article.txt
```

Example output row:

| # | input | response |
|---|---|---|
| 2 | I got locked out of my account after changing my password yesterday. | Category: Access · Priority: Medium · Summary: User is locked out after a recent password change. · First step: Unlock the account in Active Directory and check for devices still using the old password. |

## Tests

The tests use a fake client, so they run without an API key or internet:

```bash
pytest -v
```

They check input parsing, the prompt template, the retry logic, and the CSV output.

## What I practiced

- Calling an LLM API from Python with the `openai` library
- Keeping secrets in environment variables
- Prompt engineering: system messages, fixed output formats, reusable templates
- Error handling and retries for API calls
- Writing tests that don't depend on a paid external service

## Tools

Python, OpenAI API, pytest, CSV
