# Impact Analysis chat

This extension shares the web app’s parsing, local AI and reporting rules. It keeps a separate in-memory cohort. The preview and Meta adapter run as separate processes and never synchronise data. Use fictional information only.

## Try the preview

From the repository root, run the following once to prepare the environment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-bot.txt
```

Run `.venv/bin/python whatsapp.py` and open [the chat preview](http://127.0.0.1:8001/). Keep it on loopback. All tabs share the same session. Refreshing hides the conversation but keeps decisions in memory. Reset or restart the process to clear them.

### Monthly programme updates

Start with a plain-language update in an empty chat. No register is required. Try “We conducted a financial literacy session today. 42 women attended and 15 opened bank accounts.” Then send “Generate this month's impact report.” or choose Report. Send PDF to download it.

The chat groups messages by month received on the server. Local AI places original statements under headings. Bracketed numbers identify updates. Exact duplicate messages are ignored. Check dates, participant overlap and headings before sharing. Use fictional, non-identifying notes because the report quotes them directly. Without AI, the report lists the original notes. The demo accepts up to 12 updates and 2,200 characters per month. Save the PDF before switching workflows with Reset.

### Graduate tracking

1. Send **sample**, then **review**. Alternatively attach a UTF-8 CSV up to 100 KB or paste the register below as one WhatsApp message. The preview has a CSV picker.
2. Send one dated message per update. The register determines the valid follow-up dates. Repeated and invalid updates leave decisions unchanged.
3. Check the original line and any suggested barrier. Send **confirm** to approve the proposal, or choose **1** working, **2** out of work, **3** unclear or **4** unknown. A manual choice uses the last submitted line by default. A reply like **2 2** selects out of work using line 2. Manual choices omit the suggested barrier.
4. **review Y001** revisits one graduate. **review** opens the next outstanding case. New evidence reopens that graduate. A missed call may require choosing the earlier source explicitly.
5. **report** gives aggregate results. **pdf** creates a one-page attachment. Unreviewed records count as unknown. **reset cohort** deletes this session’s records.

Example register

```csv
graduate_id,graduation_date
Y001,2026-01-01
```

Example messages, sent separately after loading that register

```text
2026-04-01 | Y001 | I left my job. Interview tomorrow.
3
2026-04-03 | Y001 | I have no paid work today.
2 2
report
pdf
```

AI uses local Ollama with qwen3-coder:30b. Without it, use numbered replies. No external AI provider receives messages from the app. Live WhatsApp messages and attachments travel through Meta.

## Connect a single Meta test sender

Use a Meta developer app with WhatsApp Cloud API enabled, a test business number and an allowed test recipient. See [Meta’s platform guide](https://developers.facebook.com/documentation/business-messaging/whatsapp/overview/) and [webhook verification](https://developers.facebook.com/docs/graph-api/webhooks/getting-started/).

Set these environment variables privately in the process environment. Keep tokens out of chat, screenshots and Git. The server does not load .env files automatically.

| Variable | Value |
|---|---|
| WA_VERSION | Graph API version shown by Meta, including the v prefix |
| WA_PHONE_ID | Numeric business phone number ID from API setup |
| WA_SENDER | One permitted tester’s WhatsApp ID, country code and digits only |
| WA_TOKEN | Access token with WhatsApp messaging permission |
| WA_SECRET | Meta app secret for validating event signatures |
| WA_VERIFY | Random verification token you choose and repeat in the webhook settings |

Start `.venv/bin/python whatsapp.py --live`. Route only the public HTTPS path /webhook to http://127.0.0.1:8002/webhook through a trusted reverse proxy or tunnel. Preserve the raw request body and signature header. Never expose ports 8000 or 8001. In Meta’s WhatsApp settings, register that HTTPS callback, enter the matching verify token and subscribe to messages for the test business account. Send **help** from the permitted tester’s phone to start.

The bot checks the business number and sender before queuing a reply. It supports inbound text and CSV documents when delivered as supported media. Paste a small register if CSV delivery is unavailable. See Meta’s [media retrieval](https://www.postman.com/meta/whatsapp-business-platform/request/ptjyi84/retrieve-media-url) and [PDF delivery by media ID](https://www.postman.com/meta/whatsapp-business-platform/request/zjtbdpz/send-document-message-by-id) examples.

## Test status

Run `.venv/bin/python -m unittest`. Local tests cover signed requests, unauthorised senders, mocked PDF delivery, invalid evidence and manual fallback. The mobile preview was exercised with real local inference and a downloaded PDF. Live callbacks, inbound media and outbound delivery still need a Meta test account. The queue, the most recent 1,000 processed message IDs and decisions are memory-only. There is no durable retry after delivery failure. This single-sender prototype is unsuitable for real participant records.
