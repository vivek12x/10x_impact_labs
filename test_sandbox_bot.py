import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from socketserver import ThreadingTCPServer
from threading import Thread
from unittest.mock import MagicMock, patch
from urllib.parse import urlencode

import sandbox_bot as bot

CONFIG = dict(TWILIO_ACCOUNT_SID="AC"+"0"*32, TWILIO_AUTH_TOKEN="test-only",
              TWILIO_FROM="whatsapp:+15550000001",TWILIO_USER="whatsapp:+15550000002",
              PUBLIC_URL="https://example.org")


@patch.dict(os.environ,CONFIG)
class SandboxTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(patch.object(bot,"DB",Path(folder.name)/"test.db"))
        bot.initialize()

    def data(self,n,text,**extra):
        return dict(AccountSid=CONFIG["TWILIO_ACCOUNT_SID"],From=CONFIG["TWILIO_USER"],
                    To=CONFIG["TWILIO_FROM"],MessageSid=f"SM{n:032x}",Body=text,**extra)

    def db(self):
        db=self.enterContext(closing(sqlite3.connect(bot.DB)))
        db.row_factory=sqlite3.Row
        return db

    def latest(self,db):
        return db.execute("SELECT rowid,* FROM inbox ORDER BY rowid DESC LIMIT 1").fetchone()

    def test_signed_delivery_and_restart(self):
        server=self.enterContext(ThreadingTCPServer(("127.0.0.1",0),bot.Handler))
        Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.shutdown)
        data=self.data(1,"42 women attended.")
        for sender,valid,expected in [(CONFIG["TWILIO_USER"],False,403),("whatsapp:+15551112222",True,403),
                                      (CONFIG["TWILIO_USER"],True,200),(CONFIG["TWILIO_USER"],True,200)]:
            data["From"]=sender
            signature=bot.RequestValidator("test-only").compute_signature("https://example.org/twilio",data)
            with closing(HTTPConnection(*server.server_address,timeout=4)) as conn:
                conn.request("POST","/twilio",urlencode(data),{"Content-Type":"application/x-www-form-urlencoded",
                             "X-Twilio-Signature":signature if valid else "bad"})
                self.assertEqual(conn.getresponse().status,expected)
        bot.initialize()
        db=self.db()
        self.assertEqual(db.execute("SELECT count(*) FROM inbox").fetchone()[0],1)
        self.assertEqual(json.loads(self.latest(db)["payload"])["Body"],data["Body"])

    @patch("programme.classify",side_effect=OSError)
    def test_reporting(self,_):
        bot.store(self.data(1,"15 attended"),"2026-12-10")
        bot.store(self.data(2,"20 attended"),"2027-01-02")
        bot.store(self.data(3,"Generate last month's impact report."),"2027-01-03")
        db=self.db()
        row=self.latest(db)
        bot.store(self.data(4,"future entry"),"2027-01-04")
        report=bot.reply(db,row)
        self.assertIn("15 attended",report)
        self.assertNotIn("20 attended",report)
        self.assertIn("AI unavailable",report)
        bot.store(self.data(5,"report 2027-01"),"2027-01-05")
        result=bot.reply(db,self.latest(db))
        self.assertIn("future entry",result)
        self.assertNotIn("Generate last",result)
        self.assertNotIn("15 attended",result)
        self.assertEqual(bot.command("gimme the glance of the messages which i have sent"),"report")

    @patch("programme.classify",side_effect=OSError)
    @patch("sandbox_bot.fetch_media",return_value=b"activity,count\ntraining,15")
    def test_file_and_pdf(self,*_):
        db=self.db()
        bot.store(self.data(1,"",MediaUrl0="https://api.twilio.com/test",MediaContentType0="text/csv"),"2026-12-01")
        self.assertIn("saved",bot.reply(db,self.latest(db)))
        db.commit()
        bot.store(self.data(2,"report"),"2026-12-02")
        self.assertIn("count: 15",bot.reply(db,self.latest(db)))
        bot.store(self.data(3,"pdf"),"2026-12-02")
        row=self.latest(db)
        pdf=bot.reply(db,row)
        self.assertTrue(pdf.startswith(b"%PDF"))
        client=MagicMock()
        client.messages.create.return_value.sid="fake"
        bot.deliver(db,client,row,pdf)
        args=client.messages.create.call_args.kwargs
        self.assertEqual(args["to"],CONFIG["TWILIO_USER"])
        self.assertRegex(args["media_url"][0],r"^https://example.org/reports/[\w-]{43}\.pdf$")

    def test_untrusted_host(self):
        with self.assertRaises(ValueError):
            bot.fetch_media("https://api.twilio.com.evil.example/file")
