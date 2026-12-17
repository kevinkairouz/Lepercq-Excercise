# Lepercq Document Extraction Tool/Excericse

A command line tool that reads documents and extracts a structured JSON record for each one, flagging anything uncertain for human review.

## How to run

1. `pip install langchain-anthropic langgraph pydantic python-dotenv`
2. `cp .env.example .env` and paste your Anthropic API key
3. `python main.py`

The script processes the samples in sampleData/, writes one JSON record per document, then prints each model answer next to the expected answer and the total number of fields correct.

## Design choices

- **LangGraph pipeline:**  load files → model review → write records. The graph provides the best of both worlds, as it provides an easy-to-understand workflow while at the same time allowing us to add steps & complexities down the line, such as sending notifications/emails, updating spreadsheets, and more

- **Custom Pydantic schema + structured output, handles rule 3:** the model's output is validated against `Document` type. Invalid output raises a `ValidationError`, which triggers a retry via a conditional edge. 
- **The prompt handles rules 1 and 2:** the system prompt tells the model to use null for missing values and flag ambiguity (e.g. `05/12/2026` could be May 12 or Dec 5) instead of choosing.
- **Claude Sonnet:** Balanced model that is cost-effective and strong at multi-step reasoning, and provides swift responses
- **Scoring:** compares 7 fields per document. `review_reason` is excluded because it's free text.

## Results

Consistently **27/28 fields correct** on the four samples. The common misses: [sample3 `reference` returns "2291" instead of "Invoice 2291" or `counterparty` Alder Bay Growth Fund, Luxembourg instead of "Alder Bay Partners"].

## What still breaks
- The file list is hardcoded to `sample1–4.txt` instead of reading every `.txt` in the folder, so new files (including my two extra samples) need a code change to run.
- If validation fails twice, no fallback record is created, so the batch isn't flagged (rule 3's last step).
- The whole batch is retried on one failure instead of just the failing document.
- Output is appended to the source `.txt` files, so rerunning feeds previous output back to the model. The samples must be cleaned between runs.
- The model computes derived dates (e.g. "30 days from 3 December") itself. These should be checked in code.

## With another week

- Glob the input folder and write output to a separate `output/` folder
- Per-document retry and a flagged fallback record after the second failure
- Code-level checks on top of the prompt: force a flag when key fields are null, regex for ISO currency and YYYY-MM-DD dates
- PDF input
- Print a draft email to the approver for flagged records (never sent)

## AI tools used

Claude (Opus) as a code reviewer: it flagged issues like non-nullable fields forcing invented values, suggested switching to Pydantic for validation, and helped debug the retry logic and an f-string error. The pipeline, prompt, test script and sample documents are mine.