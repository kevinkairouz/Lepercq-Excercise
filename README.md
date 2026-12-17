# Lepercq Document Extraction Tool/Exercise

A command line tool that reads documents and extracts a structured JSON record for each one, flagging anything uncertain for human review.

## How to run

1. `pip install langchain-anthropic langgraph pydantic python-dotenv`
2. `cp .envexample .env` and paste your Anthropic API key
3. `python main.py`

The script processes the samples in sampleData/, writes one JSON record per document, then prints each model answer next to the expected answer and the total number of fields correct.

## Design choices

- **LangGraph pipeline:** load files → model review → write records → draft emails. The graph provides the best of both worlds: an easy-to-understand workflow while allowing us to add steps & complexities down the line, such as sending notifications/emails and updating spreadsheets.

<img src="workflow.png" alt="Workflow" width="200">

- **Custom Pydantic schema + structured output, handles rule 3:** the model's output is validated against `Document` type. Invalid output raises a `ValidationError`, which triggers a retry via a conditional edge. 
- **The prompt handles rules 1 and 2:** the system prompt tells the model to use null for missing values and flag ambiguity (e.g. `05/12/2026` could be May 12 or Dec 5) instead of choosing.
- **Claude Sonnet:** Balanced model that is cost-effective and strong at multi-step reasoning, and provides swift responses
- **Scoring:** compares 7 fields per document. `review_reason` is excluded because it's free text.

## Bonus: draft approver emails
For every record with `needs_human_review = True`, a sub-agent (Claude Haiku) drafts a short email to the approver: a subject and body built from the record's fields and `review_reason`. Drafts are validated against an `EmailType` schema (subject, body) and **printed to the console only**. The tool never sends anything: no email libraries or credentials are used.

Example:
    Review Needed: Distribution Notice ABGF2-D-031 (Alder Bay Partners)
    ...
    Reason for review: The payment date 05/12/2026 is ambiguous... 

    Best regards,
    Lepercq Email Assistant

## Results
Consistently **27/28 fields correct** on the four samples. The miss is either sample3 `reference` ("Invoice 2291" instead of "2291") or sample2 `counterparty` ("Alder Bay Growth Fund, Luxembourg" instead of "Alder Bay Partners").

## What still breaks
- The whole batch is retried on one failure instead of just the failing document.
- Output is appended to the source .txt files, so the samples must be cleaned before rerunning.
- The common misses that keep the scoring at 27/28 instead of 28/28: [sample3 `reference` returns "Invoice 2291" instead of "2291" or `counterparty` Alder Bay Growth Fund, Luxembourg instead of "Alder Bay Partners"].


## With another week
- Apply Chain of Thought prompt engineering technique, to help keep scoring more consistent 
- Read every .txt file in the folder (not just sample1–4) and save results to a separate output folder 
- Provide the Agent with MCP (external tools) so emails can be placed in a drafts folder of a user's email, using FastMCP's Client or LangChain's MCP Adapter
- PDF compatibility by using python's pypdf library  
- File Organization, to keep the project organized 
- Implement Machine Learning models with sci-kit learn and Pytorch to utilize fewer tokens 


## Custom Samples 
- kevinSample1.txt: Purposely excludes the currency and the date to test if the model will give a best guess regarding the currency by using the amount as a context clue, and give a best guess to the date by using keywords provided in the text.

- kevinSample2.txt: Purposely provides a messy reference to test whether the model will get tricked by the inclusion of a symbol at the end of the Notice ID

## AI tools used
Claude (Sonnet) as a debugger, and assistance for the README.md file: it helped fix a bug that prevented from printing a record to the console (f string issue that resided in Python 3.11) . 