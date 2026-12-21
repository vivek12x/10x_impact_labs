import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pypdf import PdfReader

from app import HEADINGS, app


class ChatTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(app.config, DATABASE=Path(tmp) / "chat.db", TESTING=True))
        self.client = app.test_client()
        with self.client.get("/") as page:
            self.assertEqual(page.status_code, 200)

    def send(self, message, **files):
        return self.client.post(
            "/chat", headers={"X-Impact": "chat"}, data=dict(message=message, **files)
        )

    @patch("app.ask")
    def test_chat_report_and_pdf(self, ask):
        ask.side_effect = [
            {"facts": [], "intent": "update", "reply": "85 attended."},
            {"facts": [], "intent": "chat", "reply": "85 in the register."},
            dict.fromkeys(HEADINGS, "85 attended [1]."),
        ]
        self.assertEqual(
            self.send("", file=(io.BytesIO(b"attended\n85"), "data.csv")).status_code, 200
        )
        self.assertEqual(self.review(1, "data.csv\nattended\n85").status_code, 200)
        self.send("Give me a glance")
        self.send("report")
        self.assertEqual(ask.call_args.args[0]["sources"], {"1": "data.csv\nattended\n85"})
        self.send("Can I get a PDF?")
        self.assertEqual(ask.call_count, 3)
        pdf = self.client.get("/pdf/4")
        self.assertEqual(len(PdfReader(io.BytesIO(pdf.data)).pages), 1)
        other = app.test_client()
        self.assertEqual(other.get("/chat").json, [])
        self.assertEqual(other.get("/pdf/4").status_code, 404)
        self.assertEqual(len(self.client.get("/chat").json), 4)

    def test_invalid_input(self):
        self.assertEqual(self.client.post("/chat").status_code, 403)
        self.assertEqual(self.send("", file=(io.BytesIO(b"bad"), "bad.docx")).status_code, 400)
        self.assertEqual(self.send("x" * 12001).status_code, 400)
        self.send("Can I get a PDF?")
        self.assertFalse(self.client.get("/chat").json[-1]["pdf"])

    def review(self, idx, text, status="approved", period="2026-12"):
        return self.client.post(
            f"/review/{idx}",
            headers={"X-Impact": "chat"},
            data={"status": status, "text": text, "period": period},
        )

    @patch("app.ask")
    def test_checks_and_month(self, ask):
        ask.return_value = {"facts": [], "intent": "update", "reply": "Update received."}
        for n in [85, 90, 85]:
            self.send("", file=(io.BytesIO(f"Village,Attended\nHill,{n}".encode()), "register.csv"))
        rows = self.client.get("/chat").json
        self.assertIn("Conflicting", str(rows[1]["warnings"]))
        self.assertIn("Same update", str(rows[2]["warnings"]))
        self.send("report")
        self.assertIn("Review", self.client.get("/chat").json[-1]["reply"])

        def approve(i, **kw):
            return self.review(i, rows[i - 1]["effective"], **kw).status_code

        self.assertEqual(approve(1), 200)
        self.assertEqual(approve(2), 409)
        self.assertEqual(approve(3), 409)
        self.assertEqual(approve(3, status="excluded"), 200)
        self.assertEqual(approve(2, period="2026-11"), 200)
        ask.side_effect = lambda data, fields, prompt: dict.fromkeys(fields, "Reached 200 [1].")
        self.send("monthly report", month="2026-12")
        self.assertEqual(list(ask.call_args.args[0]["sources"]), ["1"])
        self.assertIn("Withheld", self.client.get("/chat").json[-1]["reply"])
        self.assertEqual(self.review(1, "Village,Attended\nHill,83").status_code, 200)
        self.send("pdf")
        self.assertIn("83", ask.call_args.args[0]["sources"]["1"])
        self.assertEqual(self.client.get("/chat").json[0]["facts"][0]["count"], 83)

    def test_history(self):
        self.send("report")
        h = {"X-Impact": "chat"}
        new = self.client.post("/new", headers=h).json["id"]
        self.assertEqual(self.client.get(f"/chat?thread={new}").json, [])
        self.assertEqual(len(self.client.get("/threads").json["items"]), 2)
        self.assertEqual(len(self.client.get("/chat").json), 1)
        self.assertEqual(app.test_client().get(f"/chat?thread={new}").status_code, 404)

    def test_source_references(self):
        from app import clean_refs

        self.assertEqual(
            clean_refs("37 attended [source_1]. See [source 19].", {"19"}), "37 attended. See [19]."
        )

    def test_evidence(self):
        from evidence import checked_facts, register, validate

        facts, repeats = register("Village,Attended\nHill,12\nHill,12")
        self.assertEqual(repeats, [(2, 3)])
        self.assertEqual(len(facts), 1)
        _, repeats = register("Participant_ID,Event,Note\nP1,A,old\nP1,A,new\nP1,B,new")
        self.assertEqual(repeats, [(2, 3)])
        candidate = {"metric": "Attendance", "scope": "Hill", "count": 14, "quote": "Hill 12"}
        self.assertFalse(checked_facts("Hill 12", [candidate]))
        self.assertFalse(validate("14 attended [1].", {"1": "12 attended"}))
        self.assertFalse(validate("12 attended [2].", {"1": "12 attended"}))
        self.assertTrue(validate("12 attended [1].", {"1": "12 attended"}))

    @patch.dict("os.environ", {"VERCEL": "1", "OPENROUTER_API_KEY": "demo"})
    @patch("app.requests.post")
    def test_free_router(self, post):
        from app import ask

        post.return_value.json.return_value = {
            "choices": [{"message": {"content": '{"reply":"Confirmed"}'}}]
        }
        with app.test_request_context("/"):
            result = ask({"message": "Test"}, {"reply": {"type": "string"}}, "Test")
        self.assertEqual(result["reply"], "Confirmed")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer demo")
        self.assertEqual(post.call_args.kwargs["json"]["response_format"]["type"], "json_schema")
        self.assertTrue(all(m.endswith(":free") for m in post.call_args.kwargs["json"]["models"]))
        self.assertEqual(
            post.call_args.kwargs["json"]["provider"]["max_price"], {"prompt": 0, "completion": 0}
        )
        self.assertEqual(self.client.get("/").status_code, 503)

    @patch("app.ask")
    def test_explicit_note(self, ask):
        ask.return_value = {"facts": [], "intent": "chat", "reply": "Confirmed?"}
        self.send("Field note: In Rampur 90 women attended the workshop.")
        row = self.client.get("/chat").json[-1]
        self.assertEqual(row["status"], "pending")
        self.assertEqual(row["facts"][0]["count"], 90)

    @patch("app.ask")
    def test_restore_unchanged_source_without_ai(self, ask):
        ask.return_value = {"intent": "update", "reply": "Recorded.", "facts": []}
        note = "Field note: In Lakeview 24 students attended."
        self.send(note)
        ask.side_effect = AssertionError("Unchanged evidence needs no inference")
        for status in ["approved", "excluded", "approved"]:
            self.assertEqual(self.review(1, note, status).status_code, 200)
            self.assertEqual(self.client.get("/chat").json[0]["status"], status)

    @patch("app.ask")
    def test_report_during_outage(self, ask):
        import requests

        ask.return_value = {"intent": "update", "reply": "Saved.", "facts": []}
        for i, note in enumerate(
            ["Mandya camp served 200 people.", "Mysuru distributed 150 kits.", "Excluded event."], 1
        ):
            self.send(note)
            self.review(i, note, "excluded" if i == 3 else "approved")
        ask.side_effect = requests.Timeout()
        self.assertEqual(self.send("generate a report").status_code, 200)
        report = self.client.get("/chat").json[-1]["reply"]
        self.assertIn("Evidence only", report)
        self.assertIn("200", report)
        self.assertIn("150", report)
        self.assertNotIn("Excluded event", report)
        self.send("pdf")
        pdf = PdfReader(io.BytesIO(self.client.get("/pdf/5").data))
        self.assertEqual(len(pdf.pages), 1)
        self.assertIn("Mandya", pdf.pages[0].extract_text())
        self.assertIn("AI unavailable", pdf.pages[0].extract_text())
