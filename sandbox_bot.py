"""Twilio WhatsApp Sandbox. Run one worker per SQLite database."""
from contextlib import closing
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from socketserver import ThreadingTCPServer
from threading import Thread
from urllib.parse import parse_qsl, urlsplit
import csv
import io
import json
import os
import re
import secrets
import sqlite3
import time

import requests
from twilio.request_validator import RequestValidator
from twilio.rest import Client
from twilio.http.http_client import TwilioHttpClient

from bot import pdf_bytes
from programme import programme_report

ROOT = Path(__file__).parent / ".impact-data"
DB = ROOT / "sandbox.db"
MAX_MEDIA = 16 * 1024 * 1024
REPORT = re.compile(
    r"(?:(?:can|could|would) you )?(?:please )?"
    r"(?:(?:give me|gimme|send|show|make|generate|prepare|create|share)(?: me)? )?"
    r"(?:(?:a|an|the|my|our|quick|brief|monthly|this month['’]s|last month['’]s|impact|programme|pdf) )*"
    r"(?:report|summary|recap|overview|glance|summari[sz]e|pdf)"
    r"(?: (?:of|for|from) (?:the |my |our )?(?:updates|messages|this month|last month|all time|\d{4}-\d{2})(?: which i have sent)?)?"
    r"(?: (?:this month|last month|all time|\d{4}-\d{2}))?(?: as (?:a )?pdf)?"
)


def command(text):
    query = " ".join(text.lower().rstrip(" .!?").split())
    if query in ("hi", "hello", "help", "start"):
        return "help"
    if query in ("summarize my messages","summarise my messages","what did i send","what did i send?"):
        return "report"
    if not REPORT.fullmatch(query):
        return "update"
    return "pdf" if "pdf" in query else "report"


def initialize():
    DB.parent.mkdir(mode=0o700,exist_ok=True)
    with closing(sqlite3.connect(DB)) as db:
        db.executescript("""
          CREATE TABLE IF NOT EXISTS inbox (
            sid TEXT PRIMARY KEY, sender TEXT NOT NULL, received TEXT NOT NULL,
            kind TEXT NOT NULL, payload TEXT NOT NULL, state TEXT DEFAULT 'pending',
            attachment BLOB, media_state TEXT DEFAULT '', reply_sid TEXT);
          CREATE TABLE IF NOT EXISTS downloads (key TEXT PRIMARY KEY, expires INTEGER, pdf BLOB);
        """)


def store(params, received):
    if (params.get("AccountSid") != os.environ["TWILIO_ACCOUNT_SID"]
            or params.get("From") != os.environ["TWILIO_USER"]
            or params.get("To") != os.environ["TWILIO_FROM"]):
        raise PermissionError
    sid = params["MessageSid"]
    if not re.fullmatch(r"(?:SM|MM)[a-fA-F0-9]{32}",sid):
        raise ValueError
    kind = "update" if params.get("MediaUrl0") else command(params.get("Body","").strip())
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("INSERT INTO inbox(sid,sender,received,kind,payload) VALUES(?,?,?,?,?) ON CONFLICT(sid) DO NOTHING",
                   (sid,params["From"],received,kind,json.dumps(params)))


def fetch_media(url):
    target = urlsplit(url)
    if target.scheme != "https" or target.netloc != "api.twilio.com":
        raise ValueError
    auth = (os.environ["TWILIO_ACCOUNT_SID"],os.environ["TWILIO_AUTH_TOKEN"])
    with requests.get(url,auth=auth,stream=True,timeout=20,allow_redirects=False) as response:
        if response.is_redirect:
            # Never send account credentials to the signed download host.
            location = response.headers["Location"]
            dst = urlsplit(location)
            if dst.scheme != "https" or not dst.netloc.endswith((".twiliocdn.com",".twilio.com")):
                raise ValueError
            with requests.get(location,stream=True,timeout=20,allow_redirects=False) as download:
                return bounded_media(download)
        return bounded_media(response)


def bounded_media(response):
    if response.status_code != 200:
        raise ValueError
    content = response.raw.read(MAX_MEDIA+1,decode_content=True)
    if not content or len(content)>MAX_MEDIA:
        raise ValueError
    return content


def evidence(payload, attachment):
    text = payload.get("Body","").strip()
    if attachment and payload.get("MediaContentType0","").split(";")[0] in ("text/csv","text/plain"):
        try:
            decoded = attachment.decode("utf-8-sig")
            if payload["MediaContentType0"].startswith("text/csv"):
                rows = csv.DictReader(io.StringIO(decoded),strict=True)
                decoded = "\n".join(", ".join(f"{k}: {v}" for k,v in row.items()) for row in rows)
            text += "\n"+decoded
        except (csv.Error, UnicodeError):
            pass
    if payload.get("Latitude") and payload.get("Longitude"):
        text += "\nLocation shared"
    return text.strip()


def generate(db, row):
    query = json.loads(row["payload"])["Body"].lower()
    when = datetime.fromisoformat(row["received"])
    match = re.search(r"\b\d{4}-\d{2}\b",query)
    month = ""
    if match:
        month = match[0]
        if not 1 <= int(month[-2:]) <= 12:
            return "Use a month like report 2026-05."
    elif "last month" in query:
        month = (when.replace(day=1)-timedelta(days=1)).strftime("%Y-%m")
    elif "this month" in query or "monthly" in query:
        month = when.strftime("%Y-%m")
    notes, files = [], 0
    for entry in db.execute("""SELECT payload,attachment,media_state FROM inbox
        WHERE sender=? AND kind='update' AND rowid<? AND received LIKE ? ORDER BY rowid""",
        (row["sender"],row["rowid"],month+"%")):
        text = evidence(json.loads(entry["payload"]),entry["attachment"])
        if text:
            notes.append(text)
        if entry["media_state"]:
            files += 1
    if not notes:
        return "No text updates for this period. Add a note or caption first."
    # Keep each inference inside the local model's context window.
    chunks = []
    for note in notes:
        for i in range(0,len(note),2500):
            piece = note[i:i+2500]
            if not chunks or sum(map(len,chunks[-1]))+len(piece)>2500 or len(chunks[-1])>=20:
                chunks.append([])
            chunks[-1].append(piece)
    period = month or "All time"
    sections = [("Impact report",f"{period} / {len(notes)} text updates")]
    checks = []
    ai_used = False
    for i,chunk in enumerate(chunks,1):
        grouped = programme_report(chunk,period)
        if "unavailable" in grouped[0][-1]:
            checks.append("AI unavailable for some notes. Original statements shown.")
        else:
            ai_used = True
        for title,*lines in grouped[1:-1]:
            sections.append((f"Part {i} / {title}" if len(chunks)>1 else title,*lines))
        checks.extend(grouped[-1][1:])
    if ai_used:
        sections[0] += ("Field statements grouped by local AI. Check the cited notes.",)
    if files:
        checks.append(f"{files} media messages. Only text, captions and readable CSV/TXT included.")
    sections.append(("Before sharing",*dict.fromkeys(checks)))
    if row["kind"]=="pdf":
        return pdf_bytes(sections)
    return "\n\n".join("\n".join(group) for group in sections)


def reply(db,row):
    if row["kind"]=="help":
        return ("Impact Analysis | Use fictional data only. Send field updates or CSV files. "
                "Try report, summary, report this month, report 2026-05 or PDF. "
                "Messages stay on this Mac. Files other than CSV/TXT need captions.")
    if row["kind"]!="update":
        return generate(db,row)
    payload=json.loads(row["payload"])
    if not payload.get("MediaUrl0"):
        return "Update saved. Send report when ready."
    try:
        data = fetch_media(payload["MediaUrl0"])
    except (ValueError,OSError,requests.RequestException):
        db.execute("UPDATE inbox SET media_state='failed' WHERE sid=?",(row["sid"],))
        return "Message saved, but the file download failed. Resend the file or paste the details."
    db.execute("UPDATE inbox SET attachment=?, media_state='saved' WHERE sid=?",(data,row["sid"]))
    return "Attachment saved. Reports use captions and readable CSV/TXT. Add a text description for other files."


def deliver(db,client,row,result):
    args = {"from_":os.environ["TWILIO_FROM"],"to":row["sender"]}
    if isinstance(result,bytes):
        key = secrets.token_urlsafe(32)
        db.execute("INSERT INTO downloads VALUES(?,?,?)",(key,time.time()+600,result))
        db.commit()
        args["media_url"]=[os.environ["PUBLIC_URL"]+"/reports/"+key+".pdf"]
        parts=[""]
    else:
        parts = [result[i:i+1400] for i in range(0,len(result),1400)]
    for index,part in enumerate(parts):
        if index:
            time.sleep(3)
        sent=client.messages.create(**args,body=part or None)
        db.execute("UPDATE inbox SET reply_sid=? WHERE sid=?",(sent.sid,row["sid"]))
        db.commit()


def worker(client):
    with closing(sqlite3.connect(DB)) as db:
        db.row_factory=sqlite3.Row
        while True:
            row=db.execute("SELECT rowid,* FROM inbox WHERE state='pending' ORDER BY rowid LIMIT 1").fetchone()
            if not row:
                time.sleep(.4)
                continue
            try:
                result=reply(db,row)
                db.commit()
                deliver(db,client,row,result)
                state="accepted"
            except Exception as error:
                print("Reply failed",type(error).__name__,getattr(error,"code",None),flush=True)
                state="failed"
            with db:
                db.execute("UPDATE inbox SET state=? WHERE sid=?",(state,row["sid"]))
                db.execute("DELETE FROM downloads WHERE expires<?",(time.time(),))
            time.sleep(3)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def respond(self,status,body=b"",mime="text/plain"):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        if self.command!="HEAD":
            self.wfile.write(body)

    def do_GET(self):
        match=re.fullmatch(r"/reports/([\w-]{43})\.pdf",self.path)
        if match:
            with closing(sqlite3.connect(DB)) as db:
                result=db.execute("SELECT pdf FROM downloads WHERE key=? AND expires>?",(match[1],time.time())).fetchone()
            if result:
                return self.respond(200,result[0],"application/pdf")
        self.respond(404)

    do_HEAD=do_GET

    def do_POST(self):
        if self.path!="/twilio":
            return self.respond(404)
        if self.headers.get_content_type()!="application/x-www-form-urlencoded":
            return self.respond(415)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=100000:
                return self.respond(413)
            pairs=parse_qsl(self.rfile.read(size).decode(),keep_blank_values=True,errors="strict",max_num_fields=150)
            params=dict(pairs)
            if len(pairs)!=len(params):
                return self.respond(400)
            validator=RequestValidator(os.environ["TWILIO_AUTH_TOKEN"])
            if not validator.validate(os.environ["PUBLIC_URL"]+"/twilio",params,self.headers.get("X-Twilio-Signature","")):
                return self.respond(403)
            store(params,datetime.now().astimezone().isoformat())
        except PermissionError:
            return self.respond(403)
        except (ValueError,KeyError):
            return self.respond(400)
        except sqlite3.Error:
            return self.respond(503)
        self.respond(200,b"<Response/>","text/xml")


if __name__=="__main__":
    import getpass
    os.umask(0o077)
    for name in ("TWILIO_ACCOUNT_SID","TWILIO_AUTH_TOKEN","TWILIO_FROM","TWILIO_USER","PUBLIC_URL"):
        if not os.getenv(name) and sys.stdin.isatty():
            os.environ[name]=getpass.getpass(name+" (hidden): ").strip()
        if not os.getenv(name):
            sys.exit("Missing "+name)
    if not re.fullmatch(r"AC[a-fA-F0-9]{32}",os.environ["TWILIO_ACCOUNT_SID"]):
        sys.exit("Invalid Twilio account SID")
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+",os.environ["PUBLIC_URL"]):
        sys.exit("PUBLIC_URL must be an HTTPS origin without trailing slash")
    if not all(re.fullmatch(r"whatsapp:\+[1-9]\d{6,14}",os.environ[k]) for k in ("TWILIO_FROM","TWILIO_USER")):
        sys.exit("Use whatsapp:+ followed by the country code and number")
    initialize()
    ThreadingTCPServer.allow_reuse_address=True
    with ThreadingTCPServer(("127.0.0.1",8003),Handler) as server:
        Thread(target=worker,args=(Client(http_client=TwilioHttpClient(timeout=25)),),daemon=True).start()
        print(os.environ["PUBLIC_URL"]+"/twilio",flush=True)
        server.serve_forever()
