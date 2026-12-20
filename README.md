# Impact Analysis

A local chat for NGO programme reporting. Add fictional field notes, paste conversations or attach a file. Ask questions, request a programme update, then send `pdf` to download it.

## Run locally

Use Python 3.11+ and Ollama running locally with `qwen3-coder:30b` installed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Open [Impact Analysis](http://127.0.0.1:8010). Run tests with `.venv/bin/python -m unittest`.

## Example

1. Attach a CSV with columns `Village,Attended` and a row `Rampur,85`.
2. Send “The field officer estimated 90 attended in Rampur.”
3. Ask “Which figures need verification?”
4. Open **Review**. Check the reporting month for each source. For this example approve the register and exclude the conflicting estimate. Corrections preserve the original text.
5. Open **Charts**, select Attendance and click a bar to inspect its source.
6. Choose Programme, Monthly, Executive or Donor. Click **Report**, then **Get PDF**. Monthly reports use the month confirmed during review.
7. Use **New chat** and the history menu to switch between conversations.

New evidence starts pending. Chat can discuss it, but reports require every source to be approved or excluded. Review checks matching records, some participant IDs within a register, and overlapping counts by month, event and measure. Matching depends on recognised columns and model extraction. It cannot guarantee unique beneficiaries across files. Numeric checks compare figures with cited text, which cannot verify the meaning of every claim. Previously generated reports are snapshots. Regenerate after edits.

The Python server extracts CSV, TXT, XLSX, DOCX and text PDF content. Legacy DOC uses macOS textutil. Use small files under 4 MB and 12,000 source characters per chat. No OCR. Use English for PDF output. AI can misinterpret data or citations. Review figures before sharing.

Messages, extracted text and PDFs stay in local SQLite at `.impact-data/chat.db`. History is tied to the browser cookie. Clearing it loses access. Only the previously active chat can be migrated from the older single-chat version. Keep this development server on loopback. Use fictional data only.

---

## Optional legacy Twilio integration


Send field updates over WhatsApp and request a report at any time. Python stores each signed message in SQLite. Ollama groups the original statements and ReportLab generates a one-page PDF.

## Connect a tester

1. Open the [Twilio Console](https://console.twilio.com/). In the [legacy Sandbox](https://www.twilio.com/docs/whatsapp/sandbox), activate WhatsApp and send the exact join phrase from the test phone. In the newer console, look for [Try out WhatsApp](https://www.twilio.com/docs/usage/trials/try-out-whatsapp). Confirm the account permits custom replies. Template-only trial accounts cannot deliver arbitrary generated reports through the Messages API.
2. Use Python 3.11 or newer. Run `python3 -m venv .venv` followed by `.venv/bin/python -m pip install -r requirements.txt`. Start Ollama with the local qwen3-coder:30b model available. If inference fails, the bot labels the fallback and uses original notes.
3. In another terminal run `cloudflared tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:8003`. Copy the HTTPS origin. Only expose port 8003 for this integration.
4. Run `.venv/bin/python sandbox_bot.py`. Provide the following through the hidden terminal prompts or environment variables. Do not paste secrets into chat, files or Git.
5. Configure **When a message comes in** or **Inbound → Custom** for HTTP POST to the printed URL ending in /twilio. Keep the tunnel, bot and Ollama running. Update the configured URL whenever a quick tunnel restarts.

| Setting | Value |
|---|---|
| TWILIO_ACCOUNT_SID | Account SID starting with AC |
| TWILIO_AUTH_TOKEN | Twilio account auth token for validating requests |
| TWILIO_FROM | Sandbox sender shown in Twilio, in whatsapp:+12345678900 format |
| TWILIO_USER | Joined tester, in the same format |
| PUBLIC_URL | HTTPS origin only, without path or trailing slash |

## Try a conversation

Send each line separately from the joined phone. Only use fictional data.

```text
35 women attended a tailoring workshop.
12 women missed the session due to childcare.
15 women now report earning income. No baseline was collected.
Generate this month's impact report.
report last month
report 2026-05
pdf
```

Report, recap, summary and PDF default to all saved updates. Month filters use receipt time on the host. Each field statement retains its source number within the report or part. The assistant groups evidence and flags limitations. It cannot independently verify statements or infer that different sessions reached distinct people.

## Storage and limits

Signed inbound events, including commands, are saved in .impact-data/sandbox.db before acknowledgement. Twilio retries with the same MessageSid do not create new entries. Reports exclude commands, later arrivals and other senders. Pending items resume after restart. A crash during an outbound call may cause a duplicate reply. Check failed replies locally and request the report again. One worker processes replies in order, with a delay for Sandbox rate limits.

The database is local, unencrypted, ignored by Git and retained across restarts. It includes sender information and messages. Restrict access to this Mac. Downloaded attachments up to 16 MiB are stored as bytes. Reports use message text, captions and readable UTF-8 CSV/TXT. Images, audio and other documents need a written description. Unsupported or expired downloads do not count as analysed evidence.

Long reports use multiple WhatsApp messages. PDF requests use an unguessable HTTPS link valid for ten minutes for Twilio to fetch. Oversized reports return guidance to request text. A running Mac and temporary tunnel are for testing only. No permanent cloud deployment is included.

Run `.venv/bin/python -m unittest` for automated checks. Outbound API calls in tests are mocked.
