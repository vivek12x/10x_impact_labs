import hashlib
import hmac
import json
import os
import unittest
from http.client import HTTPConnection
from importlib.util import find_spec
from queue import Queue
from socketserver import ThreadingTCPServer
from threading import Thread
from unittest.mock import patch

import whatsapp
from bot import Chat


class BotTests(unittest.TestCase):
    @patch("bot.suggest", side_effect=OSError)
    def test_manual(self, _):
        chat = Chat()
        chat.receive("graduate_id,graduation_date\n001,2026-01-01")
        note = "2026-04-01 | 001 | Interview tomorrow"
        self.assertIn("manually",chat.receive(note))
        self.assertIn("Choose a line",chat.receive("2 99"))
        chat.receive("3")
        self.assertIn("Unclear: 1",chat.receive("report"))
        self.assertIn("Nothing changed",chat.receive(note))
        self.assertIn("Nothing changed",chat.receive("2026-04-20 | 001 | Working"))
        self.assertIn("Unclear: 1",chat.receive("report"))
        chat.receive("2026-04-02 | 001 | No paid work today")
        self.assertIn("Unknown: 1",chat.receive("report"))
        chat.receive("2 2")
        self.assertIn("Out of work: 1",chat.receive("report"))
        self.assertNotIn("001",chat.receive("report"))
        chat.receive("reset cohort")
        self.assertIsNone(chat.data)

    @patch("bot.suggest",return_value={1:dict(status="working",question="Check?",theme="")})
    def test_confirmation(self, _):
        chat = Chat()
        chat.receive(register="graduate_id,graduation_date\n001,2026-01-01")
        chat.receive("2026-04-01 | 001 | I work for pay")
        self.assertIn("Unknown: 1",chat.receive("report"))
        chat.receive("confirm")
        self.assertIn("1 of 1 graduates",chat.receive("report"))

    @unittest.skipUnless(find_spec("reportlab"),"Install bot requirements for PDF")
    @patch.dict(os.environ,WA_PHONE_ID="42",WA_SENDER="123")
    @patch("whatsapp.graph",return_value={"id":"7"})
    def test_attachment(self,graph):
        chat = Chat()
        chat.receive("sample")
        whatsapp.send(chat.receive("pdf"))
        upload,send = graph.call_args_list
        self.assertIn(b"%PDF",upload.args[1])
        self.assertEqual(json.loads(send.args[1])["document"]["id"],"7")

    @patch.dict(os.environ,WA_PHONE_ID="42",WA_SENDER="123",WA_SECRET="secret",WA_VERIFY="test")
    @patch.object(whatsapp,"live",True)
    @patch.object(whatsapp,"events",new_callable=Queue)
    def test_webhook(self,queue):
        with ThreadingTCPServer(("127.0.0.1",0),whatsapp.Handler) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                conn = HTTPConnection(*server.server_address,timeout=4)
                self.addCleanup(conn.close)
                conn.request("GET","/webhook?hub.mode=subscribe&hub.verify_token=test&hub.challenge=42")
                self.assertEqual(conn.getresponse().read(),b"42")
                value = {"metadata":{"phone_number_id":"42"},"messages":[
                    {"from":"123","id":"a"},{"from":"999","id":"b"}]}
                raw = json.dumps({"entry":[{"changes":[{"field":"messages","value":value}]}]}).encode()
                signature = "sha256="+hmac.new(b"secret",raw,"sha256").hexdigest()
                for sig,code in [("wrong",403),(signature,200)]:
                    conn.request("POST","/webhook",raw,{"Content-Type":"application/json","X-Hub-Signature-256":sig})
                    self.assertEqual(conn.getresponse().status,code)
                self.assertEqual(queue.get_nowait(),[{"from":"123","id":"a"}])
                self.assertTrue(queue.empty())
            finally:
                server.shutdown()

    @patch("programme.classify",return_value={"1":"Activities and attendance","2":"Reported changes"})
    def test_programme_chat(self, model):
        chat = Chat()
        note = "We conducted a financial literacy session today. 42 women attended and 15 opened bank accounts."
        self.assertIn("No updates",chat.receive("Generate this month's impact report."))
        self.assertIn("Saved",chat.receive(note))
        self.assertIn("already",chat.receive(note))
        result = chat.receive("Generate this month’s impact report.")
        self.assertIn("42 women attended and 15 opened bank accounts.", result)
        self.assertNotIn("57",result)
        self.assertEqual(chat.receive("report"),result)
        model.assert_called_once()
        chat.receive("reset cohort")
        self.assertIn("No updates",chat.receive("report"))

    @patch("programme.classify",side_effect=OSError)
    def test_programme_offline(self, _):
        chat = Chat()
        chat.receive("12 participants mentioned childcare.")
        chat.receive("Another workshop took place today.")
        result = chat.receive("Generate this month's impact report.")
        self.assertIn("AI unavailable",result)
        self.assertIn("12 participants",result)
        self.assertIn("Another workshop",result)

    @patch("programme.classify",side_effect=OSError)
    def test_summary_is_not_a_field_update(self, _):
        chat = Chat()
        chat.receive("Our volunteers planted 1,000 saplings.")
        chat.receive("620 saplings were alive. Another 150 could not be inspected.")
        chat.receive("The coordinator wants to report that we established 1,000 trees.")
        for prompt in ("gimme the glance of the messages which i have sent",
                       "Could you summarize my messages?", "quick recap"):
            answer = chat.receive(prompt)
            self.assertIn("620 saplings",answer)
            self.assertNotIn("established",answer)
            self.assertIn("withheld",answer)
        chat.receive("How many were inspected?")
        report = chat.receive("report")
        self.assertIn("3 field update",report)
        self.assertIn("Unverified requests",report)
        self.assertNotIn("gimme",report)

    @patch("whatsapp.build_opener")
    @patch("whatsapp.ssl.create_default_context")
    @patch.dict(os.environ,WA_TOKEN="example")
    @patch("whatsapp.sys.platform","darwin")
    def test_missing_ca_bundle(self, context, opener):
        context.return_value.get_ca_certs.return_value = []
        opener.return_value.open.return_value.__enter__.return_value.read.return_value = b"ok"
        self.assertEqual(whatsapp.request("https://example.org"), b"ok")
        context.return_value.load_verify_locations.assert_called_once_with(cafile="/etc/ssl/cert.pem")
