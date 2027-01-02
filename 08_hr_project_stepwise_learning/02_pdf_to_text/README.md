# Step 02 - Get plain text out of a PDF

**Builds toward** (in `10_hr_agent_agentcore`): agent/step1_read_pdf.py -> pdf_to_text
**Needs:** Nothing but the sample PDFs in `10_hr_agent_agentcore/samples_practice`.

## Problem to solve
Resumes and the job description arrive as PDFs. Code and LLMs cannot use a PDF directly, they need text.

- **In:** the bytes of `resume_aarav.pdf`
- **Out:** one string with the text of all pages
- **Trap:** a scanned PDF has no text. Your code should be able to say "this one is empty" instead of passing nothing to the LLM.

## TODO
Open `02_pdf_to_text.py`, search for `TODO`, fill each one in order.

- [ ] `extract_pdf_text`: bytes in, text out
- [ ] `extract_pdf_file`: same, from a path
- [ ] `looks_scanned`: spot a PDF with no text layer

## Run
```bash
cd 02_pdf_to_text
uv run python 02_pdf_to_text.py
```

The file ends with a self-check. Step is done when it prints `Step 02 OK`.

## How it works
```mermaid
flowchart LR
    A["PDF file"] -->|"read_bytes()"| B["bytes"]
    B --> C["BytesIO + PdfReader"]
    C --> D["page 1 text"]
    C --> E["page 2 text"]
    D --> F["join with newline, strip"]
    E --> F
    F --> G["one string for the LLM"]
```
`pypdf` only reads an existing text layer. A scanned resume (a photo of paper) returns an empty string. The real project has the same limit. It raises an error, and the page shows that resume to HR for review.

## Think about
1. What would you add to handle a scanned resume?
2. Why pass bytes instead of a file path (think about the upload endpoint in step 05)?

Stuck? The reference code is in `../solutions/02_pdf_to_text.py`. Try for 15 minutes first.
