# Impact Analysis

**Vivek · 10x Impact Labs · AI Changemaker Cohort 2 · Round 2**

Option 1, Problem Statement 3 — Impact reporting

A programme manager has a register showing **85 attendees** and a field message estimating **90**. Which figure belongs in the monthly report?

Impact Analysis brings the register and the message into one local chat. It flags the disagreement, lets the manager review the evidence, and drafts a one-page programme update from approved sources. The original notes stay available alongside corrections.

[Run locally](#run-locally) · [Try the example](#try-the-example) · [Earlier prototypes](#earlier-prototypes) · [Tests](#tests)

## Run locally

Install [Python 3.11 or newer](https://www.python.org/downloads/) and [Ollama](https://ollama.com/download). You can use [Git](https://git-scm.com/downloads) or extract a source ZIP. The app uses a local model and SQLite. No API key, cloud account or database setup is required.

### 1. Start Ollama

Open the Ollama desktop app. If it is not already running as an app or service, run `ollama serve` in a separate terminal and leave it open.

The tested model is about 18 GB to download and needs enough free memory to run. In a new terminal, download it once and confirm it appears in the list.

```sh
ollama pull qwen3-coder:30b
ollama list
```

If the computer cannot run the default model, use a smaller locally installed Ollama model that supports JSON output. Set `OLLAMA_MODEL` to its exact name from `ollama list` in the terminal that starts the app. For example, after downloading `qwen3:4b`, run `export OLLAMA_MODEL=qwen3:4b` on macOS or Linux, or `$env:OLLAMA_MODEL = "qwen3:4b"` in PowerShell. Smaller models may give different results.

### 2. Get the source

With repository access, run the following commands. If you received a ZIP, extract it and open a terminal in the folder containing `app.py` instead.

```sh
git clone https://github.com/vivek12x/10x_impact_labs.git
cd 10x_impact_labs
```

### 3. Install and launch

**macOS or Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

### 4. Open the chat

Visit [http://127.0.0.1:8010](http://127.0.0.1:8010) on the same computer. Leave the app terminal and Ollama running. The first reply may take longer while the model loads. Stop the app with **Ctrl+C**. To restart, run only the last command for your operating system.

If the AI is unavailable, check `ollama list` and the selected model, then retry. A report labelled **Evidence only** contains approved source excerpts without AI interpretation. Once Ollama is ready, request a fresh report.

## Try the example

Use fictional data only. Save the following as `register.csv` and attach it in a new chat.

```csv
Village,Attended,Accounts opened
Rampur,85,42
```

1. Send `Field note: In Rampur 90 women attended the workshop.`
2. Ask `Which figures disagree?` Open **Review** to compare the register with the field note.
3. For this exercise, assume the signed register is authoritative. Confirm the month, approve the register and exclude the estimate. If the register needs correcting, edit it before approval.
4. Open **Charts**, choose **Attendance** and select the bar to inspect its source.
5. Choose **Donor**, click **Report**, then **Get PDF**. Reopen the conversation from the chat history menu.

**What to check** — The report should use 85 attendees and 42 accounts opened. It should leave the estimate of 90 out. The register says nothing about regular account use or changes in income.

## How the review works

- **Before approval**, the assistant can discuss pending notes, compare counts and ask for missing details. Questions and report requests are handled separately from field updates.
- **During review**, the app flags repeated rows, matching participant IDs within a register, and overlapping counts for the same event, measure and month. The reviewer can correct, approve or exclude each source. Excluded records remain visible in chat.
- **After approval**, charts link back to the evidence. Programme, monthly, executive and donor reports use different headings. Monthly reports use the month confirmed during review. Regenerate a report after editing a source. Existing PDFs remain snapshots.

## Where AI helps and where it can fail

Ollama reads field language, extracts counts with supporting quotes, answers questions and drafts the narrative. Python reads recognised spreadsheet columns directly and checks whether extracted counts appear in the quoted text. The app withholds a report section if it detects an unknown citation or a figure missing from its cited sources.

A number can appear in a source and still describe the wrong thing. During testing, an early summary attributed an account count to two sources when only the register mentioned it. I separated earlier questions from source evidence and added citation checks. A reviewer still needs to check what each number means.

## Earlier prototypes

| Approach | What happened in testing | What changed |
|---|---|---|
| Hillpath employment follow-up | A register and dated graduate updates worked for one skills programme. General field notes had no natural place in that workflow. | Made free-text updates and attachments the starting point. |
| Local WhatsApp-style preview | The preview demonstrated the chat flow. It initially rejected notes without a register and later saved some summary requests as evidence. | Separated questions, updates and report requests. |
| Meta WhatsApp Cloud API | The test business account was locked and returned error `131031`. We could not verify two-way delivery. | Tried a sandbox to test the same workflow over WhatsApp. |
| Twilio WhatsApp trial | The backend received four messages. Custom text replies failed with `21654` because the trial required a content template. The PDF also failed to reach the phone. | Moved delivery into the browser so the user could receive free-form replies and download reports directly. |
| First browser chat | It generated reports, but a correction was hard to trace and starting a new chat hid the previous conversation. | Added source review, saved decisions, linked charts and reopenable conversations. |
| Hosted demo | Free AI requests sometimes timed out or hit rate limits during report generation. | Returned to local Ollama and SQLite so reviewers can run the workflow on their own machines. |

## Code map

| File | Responsibility |
|---|---|
| [app.py](app.py) | Flask endpoints, Ollama requests, review decisions and SQLite history |
| [attachments.py](attachments.py) | Extract text and spreadsheet rows from uploads |
| [evidence.py](evidence.py) | Check counts, duplicates, conflicts and report citations |
| [report.py](report.py) | Render a one-page A4 PDF with ReportLab |
| [index.html](index.html) | Chat, review panel, charts and downloads |
| [test_chat.py](test_chat.py) | Automated workflow and evidence checks |

## Tests

```sh
.venv/bin/python -m unittest -v
```

On Windows, run `.\.venv\Scripts\python.exe -m unittest -v`. The tests use temporary databases and simulated model responses. They cover review decisions, corrections, month filters, citation checks, chat isolation, invalid input and PDF generation. Use the Rampur example above to check the actual model.

## Local storage and limits

- **Inputs** — CSV, XLSX, TXT, DOCX and text-based PDF. Legacy DOC requires macOS `textutil`. Keep requests under 4 MB and source text within 12,000 characters per chat. Scanned pages require transcription.
- **Storage** — Messages, extracted text, decisions and PDFs stay in an unencrypted local SQLite database at `.impact-data/chat.db`. Git ignores it. Clearing the browser cookie loses access to the history. Keep the development server local.
- **Next evaluation** — Test repeated visits across several registers against a manually checked list of participants. Measure missed duplicates and false matches separately before using the tool to estimate unique reach across programmes.
