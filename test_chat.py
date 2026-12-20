import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pypdf import PdfReader

from app import app, HEADINGS


class ChatTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(app.config, DATABASE=Path(tmp)/"chat.db", TESTING=True))
        self.client = app.test_client()
        with self.client.get("/") as page:
            self.assertEqual(page.status_code, 200)

    def send(self, message, **files):
        return self.client.post("/chat", headers={"X-Impact": "chat"},
                                data=dict(message=message, **files))

    @patch("app.ask")
    def test_chat_report_and_pdf(self, ask):
        ask.side_effect = [dict(intent="update", reply="85 attended."),
                           dict(intent="chat", reply="85 in the register."),
                           dict.fromkeys(HEADINGS, "85 attended [1].")]
        self.assertEqual(self.send("", file=(io.BytesIO(b"attended\n85"), "data.csv")).status_code, 200)
        self.send("Give me a glance")
        self.send("report")
        self.assertEqual(ask.call_args.args[0]["sources"], {"1":"data.csv\nattended\n85"})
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
        self.assertEqual(self.send("x"*12001).status_code, 400)
        self.send("Can I get a PDF?")
        self.assertFalse(self.client.get("/chat").json[-1]["pdf"])
