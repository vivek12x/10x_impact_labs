"""Local chat preview by default. The separate --live mode serves only /webhook."""
import hashlib
import hmac
import json
import os
from importlib.util import find_spec
import re
import secrets
import ssl
import sys
from collections import deque
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from queue import Queue, Full
from socketserver import ThreadingTCPServer
from threading import Lock, Thread
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import HTTPSHandler, Request, build_opener, HTTPRedirectHandler

from bot import Chat

chat = Chat()
lock = Lock()
events = Queue(maxsize=32)
live = False


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(url, body=None, mime="application/json"):
    headers = {"Authorization":"Bearer "+os.environ["WA_TOKEN"], "Content-Type":mime}
    context = ssl.create_default_context()
    # Some macOS Python installations omit the default CA bundle.
    if sys.platform == "darwin" and not context.get_ca_certs():
        context.load_verify_locations(cafile="/etc/ssl/cert.pem")
    opener = build_opener(NoRedirect(), HTTPSHandler(context=context))
    with opener.open(Request(url,body,headers), timeout=25) as response:
        data = response.read(1000001)
        if len(data)>1000000:
            raise ValueError("Response too large")
        return data


def graph(path, body=None, mime="application/json"):
    return json.loads(request(f"https://graph.facebook.com/{os.environ['WA_VERSION']}/{path}",body,mime))


def read_document(doc):
    media = doc["id"]
    if not media.isdigit() or not doc.get("filename","").lower().endswith(".csv"):
        return "Attach a UTF-8 CSV register."
    info = graph(media+"?phone_number_id="+os.environ["WA_PHONE_ID"])
    url = info["url"]
    if urlsplit(url).scheme != "https" or urlsplit(url).netloc != "lookaside.fbsbx.com":
        raise ValueError("Unexpected media location")
    content = request(url)
    if len(content)>100000 or hashlib.sha256(content).hexdigest()!=info["sha256"]:
        return "Check the CSV integrity and size (100 KB maximum)."
    return chat.receive(register=content.decode("utf-8-sig"))


def send(reply):
    phone = os.environ["WA_PHONE_ID"]
    payload = dict(messaging_product="whatsapp",to=os.environ["WA_SENDER"])
    if isinstance(reply,bytes):
        boundary = secrets.token_hex(18)
        parts = []
        for name,data in [('messaging_product',b'whatsapp'),('type',b'application/pdf'),
                          ('file"; filename="Impact-Analysis.pdf',reply)]:
            part = f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n'
            if data is reply:
                part += "Content-Type: application/pdf\r\n"
            parts.append(part.encode()+b"\r\n"+data+b"\r\n")
        body = b"".join(parts)+f"--{boundary}--\r\n".encode()
        media = graph(phone+"/media",body,"multipart/form-data; boundary="+boundary)
        payload.update(type="document",document=dict(id=media["id"],filename="Impact-Analysis.pdf"))
    else:
        payload.update(type="text",text=dict(body=reply))
    graph(phone+"/messages",json.dumps(payload).encode())


def process_events():
    seen = deque(maxlen=1000)
    while True:
        messages = events.get()
        for message in messages:
            if message["id"] in seen:
                continue
            seen.append(message["id"])
            try:
                if message["type"] == "document":
                    reply = read_document(message["document"])
                elif message["type"] == "text":
                    reply = chat.receive(message["text"]["body"])
                else:
                    reply = "Send a text update or a CSV register."
                send(reply)
                print("Reply accepted by Meta", flush=True)
            except HTTPError as error:
                try:
                    code = json.load(error)["error"]["code"]
                except (OSError, ValueError, KeyError, TypeError):
                    code = None
                print("Meta request failed", error.code, code if type(code) is int else "unknown", flush=True)
            except Exception as error:
                # Do not log incoming notes, tokens or media URLs.
                print("Message failed:",type(error).__name__,flush=True)


def incoming(payload):
    for entry in payload["entry"]:
        for change in entry["changes"]:
            value = change["value"]
            if change["field"] != "messages" or value["metadata"]["phone_number_id"] != os.environ["WA_PHONE_ID"]:
                continue
            for message in value.get("messages",[]):
                if message.get("from") == os.environ["WA_SENDER"] and message.get("id"):
                    yield message


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self, body="", status=200, mime="text/plain; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        host = "127.0.0.1:8001"
        return self.headers.get("Host")==host and self.headers.get("Origin","http://"+host)=="http://"+host

    def do_GET(self):
        if not live:
            if self.path == "/" and self.local():
                return self.reply(Path(__file__).with_name("chat.html").read_bytes(),mime="text/html; charset=utf-8")
            return self.reply(status=404)
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        if (url.path == "/webhook" and query.get("hub.mode")==["subscribe"]
                and hmac.compare_digest(query.get("hub.verify_token",[""])[0].encode(),os.environ["WA_VERIFY"].encode())
                and "hub.challenge" in query):
            return self.reply(query["hub.challenge"][0])
        self.reply(status=403)

    def do_POST(self):
        if self.path != ("/webhook" if live else "/chat"):
            return self.reply(status=404)
        size = self.headers.get("Content-Length","")
        if not re.fullmatch("[0-9]{1,7}",size) or int(size)>1000000:
            return self.reply(status=413)
        if self.headers.get_content_type()!="application/json":
            return self.reply(status=415)
        raw = self.rfile.read(int(size))
        if live:
            digest = hmac.new(os.environ["WA_SECRET"].encode(),raw,"sha256").hexdigest()
            if not hmac.compare_digest(("sha256="+digest).encode(),self.headers.get("X-Hub-Signature-256","").encode()):
                return self.reply(status=403)
        elif not self.local():
            return self.reply(status=403)
        try:
            data = json.loads(raw)
            if live:
                messages = list(incoming(data))
                if messages:
                    events.put_nowait(messages)
                    print("Verified messages queued:", len(messages), flush=True)
                for entry in data["entry"]:
                    for change in entry["changes"]:
                        for status in change["value"].get("statuses", []):
                            if status.get("recipient_id") == os.environ["WA_SENDER"] and status.get("status") in ("sent","delivered","read","failed"):
                                print("Reply status:", status["status"], flush=True)
                return self.reply("OK")
            text, register = data.get("text",""),data.get("register")
            if not isinstance(text,str) or (register is not None and not isinstance(register,str)):
                return self.reply(status=400)
            with lock:
                reply = chat.receive(text,register)
            return self.reply(reply,mime="application/pdf" if isinstance(reply,bytes) else "text/plain; charset=utf-8")
        except Full:
            return self.reply(status=503)
        except (ValueError,KeyError,TypeError,AttributeError,RecursionError):
            self.reply("Invalid request",400)


if __name__=="__main__":
    if not find_spec("reportlab"):
        sys.exit("Install requirements-bot.txt in the bot environment first.")
    live = sys.argv[1:]==["--live"]
    if live:
        for key in ("WA_TOKEN","WA_PHONE_ID","WA_SECRET","WA_VERIFY","WA_SENDER","WA_VERSION"):
            if not os.getenv(key):
                sys.exit(f"Missing {key}")
        if not re.fullmatch(r"v\d+\.\d+",os.environ["WA_VERSION"]) or not all(
                os.environ[k].isascii() and os.environ[k].isdigit() for k in ("WA_PHONE_ID","WA_SENDER")):
            sys.exit("Check Graph version and numeric IDs")
        Thread(target=process_events,daemon=True).start()
    ThreadingTCPServer.allow_reuse_address = True
    port = 8002 if live else 8001
    with ThreadingTCPServer(("127.0.0.1",port),Handler) as server:
        print(f"http://127.0.0.1:{port}/"+("webhook" if live else ""),flush=True)
        server.serve_forever()
