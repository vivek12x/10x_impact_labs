# Impact Analysis

**[Twilio WhatsApp Sandbox setup](TWILIO.md)** · Persistent SQLite storage, local AI and report delivery.

A three-month employment report for a fictional rural skills programme. Use synthetic data only.

Run `python3 -B server.py` with Python 3.11 or newer, then open [Impact Analysis](http://127.0.0.1:8000/). Stop the server with Ctrl+C. No Python packages are needed.

1. Choose **Review sample** or select [a register](samples/register.csv) and paste [dated notes](samples/updates.txt).
2. Review each graduate. Optional local suggestions use Ollama with the installed qwen3-coder:30b model. The app sends eligible note groups to the loopback service only when requested. If unavailable, select statuses manually.
3. Check the source line and any barrier before applying a suggestion. Unreviewed cases count as unknown. Keep conflicting responses unclear until an explicit update resolves them.
4. Preview the aggregate report and print to A4 or save as PDF. Disable browser headers and footers for a clean page.

Changes are temporary. Refreshing clears decisions. The model can misread context. Multiple substantive notes or an interview trigger conservative review even when the answer seems clear. The report measures self-reported status at follow-up, never continuous retention.

After installing the bot requirements, run `.venv/bin/python -B -m unittest` and `python3 samples/check.py` for local checks. See the [roadmap](PLAN.md) and [evaluation cases](phase-5-evaluation.md).

## Round 2 materials

- [Captioned demo](submission/Impact-Analysis.mp4)
- [One-page reflection](submission/Impact-Analysis-reflection.pdf)
- [Sample programme update](submission/sample-report.pdf)
- [Verification results and limitations](phase-8-testing.md)

The PDF shows the original batch. The demo ends with a fictional follow-up reply that raises coverage from 80% to 85%.

## WhatsApp extension

[Try the local chat](http://127.0.0.1:8001/) or follow the [preview and Meta setup guide](WHATSAPP.md). The browser report and bot keep separate sessions.
