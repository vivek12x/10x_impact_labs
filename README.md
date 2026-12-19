# Impact Analysis on the Twilio WhatsApp Sandbox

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
