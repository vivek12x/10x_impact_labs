"""One fictional cohort per conversation. No network transport here."""
import csv
import io
import re
from http.client import HTTPException
from pathlib import Path

from report import prepare, report, suggest, STATUSES

HELP = """Impact Analysis • Synthetic data only
Attach or paste a CSV register or type sample. Then send a dated update, for example
2026-04-01 | Y001 | Left my job. Interview tomorrow.
Commands: review, report, pdf, reset cohort.
Only confirmed decisions count. Restarting clears this chat's records."""
LABELS = ("Working", "Out of work", "Unclear", "Unknown")


def summary(batch, decisions):
    r = report(batch, decisions)
    rate = f"{r['rate']}%" if r["known"] else "unavailable"
    return [
        ("Three-month follow-up", f"Graduation {batch['cohort']}   /   Follow-up {batch['window'].replace('–','to')}"),
        ("Reported paid work", f"{r['working']} of {r['total']} graduates ({r['share']}% of the cohort)."),
        ("Response coverage", f"Clear answers: {r['known']} ({r['coverage']}%). Out of work: {r['out']}.",
         f"Paid work among clear answers: {rate}."),
        ("Next steps", f"Unknown: {r['unknown']}. Unclear: {r['unclear']}.",
         "Follow up on unresolved cases." if r["known"] < r["total"] else "Schedule the next check-in."),
        ("Approved barriers", ", ".join(r["themes"]) or "None approved."),
        ("Evidence limits", "Self-reported snapshot. Unreviewed cases count as unknown.",
         "This does not establish continuous employment or income gains.")
    ]


def pdf_bytes(sections):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen.canvas import Canvas

    buffer = io.BytesIO()
    c = Canvas(buffer, pagesize=A4)
    c.setTitle("Impact Analysis employment update")
    c.setFillColorRGB(.04,.35,.29)
    c.setFont("Helvetica-Bold",11)
    c.drawString(46,790,"IMPACT ANALYSIS     /     FICTIONAL SAMPLE")
    y = 735
    for title, *lines in sections:
        c.setFont("Helvetica-Bold",20 if y == 735 else 15)
        c.drawString(46,y,title)
        c.setFont("Helvetica",12)
        for line in lines:
            y -= 22
            c.drawString(46,y,line)
        y -= 48
    c.save()
    return buffer.getvalue()


class Chat:
    def __init__(self):
        self.data = None
        self.batch = None
        self.pending = None
        self.decisions = {}
        self.suggestions = {}

    def receive(self, text="", register=None):
        text = text.strip()
        cmd = text.lower()
        if text.startswith("graduate_id,"):
            register = text
        if register is not None or cmd == "sample":
            if self.batch:
                return "A cohort is open. Send reset cohort to clear it before replacing it."
            notes = ""
            if register is None:
                folder = Path(__file__).parent / "samples"
                register = (folder/"register.csv").read_text()
                notes = (folder/"updates.txt").read_text()
            data = dict(csv=register, notes=notes)
            try:
                batch = prepare(data)
            except (ValueError, csv.Error) as error:
                return f"Check the CSV. {error}"
            self.data, self.batch = data, batch
            return (f"Graduates: {len(batch['cases'])}. Window {batch['window']}. "
                    f"{len(batch['excluded'])} updates excluded.\n"
                    "Send review for AI suggestions or send YYYY-MM-DD | ID | update.")
        if cmd == "reset cohort":
            self.__init__()
            return "Cohort cleared. Send a CSV or sample."
        if not self.batch or cmd in ("help","hi","start"):
            return HELP
        if cmd in ("report", "pdf"):
            decisions = {uid:self.decisions.get(uid, {"status":"unknown"}) for uid in self.batch["cases"]}
            sections = summary(self.batch, decisions)
            if cmd == "pdf":
                return pdf_bytes(sections)
            return "\n\n".join("\n".join(section) for section in sections)+"\n\nSend pdf for a copy."
        if "|" in text:
            if len(text.splitlines()) != 1 or len(text)>500:
                return "Send one update at a time, up to 500 characters."
            data = dict(self.data, notes="\n".join(filter(None, [self.data["notes"].rstrip("\n"), text])))
            batch = prepare(data)
            if len(batch["excluded"]) != len(self.batch["excluded"]):
                return batch["excluded"][-1]+". Nothing changed."
            uid = text.split("|")[1].strip()
            self.data, self.batch = data, batch
            self.decisions.pop(uid,None)
            self.suggestions.pop(uid,None)
            return self.review(uid)
        if self.pending:
            uid = self.pending
            notes = self.batch["cases"][uid]
            proposal = self.suggestions.get(uid)
            choice = re.fullmatch(r"([1-4])(?: (\d{1,8}))?",cmd)
            if cmd == "confirm" and proposal:
                self.decisions[uid] = proposal
            elif choice:
                line = int(choice[2]) if choice[2] else notes[-1]["line"]
                if line not in [n["line"] for n in notes]:
                    return "Choose a line shown for this graduate."
                self.decisions[uid] = dict(status=STATUSES[int(choice[1])-1], line=line)
            elif cmd not in ("review", "next") and not cmd.startswith("review "):
                return "To add evidence send YYYY-MM-DD | ID | update. Use 1 working, 2 out of work, 3 unclear or 4 unknown."
            if (cmd == "confirm" and proposal) or choice:
                self.pending = None
                return f"{uid} saved.\n"+self.next_case()
        if cmd in ("review","next"):
            return self.next_case()
        if cmd.startswith("review "):
            return self.review(text[7:].strip())
        return HELP

    def next_case(self):
        for uid, notes in self.batch["cases"].items():
            if notes and uid not in self.decisions:
                return self.review(uid)
        return "No updates waiting for review. Send report or pdf."

    def review(self, uid):
        notes = self.batch["cases"].get(uid)
        if not notes:
            return "No eligible notes for that ID."
        self.pending = uid
        if uid not in self.suggestions:
            try:
                results = suggest({"cases":{uid:notes}})
                line, item = next(iter(results.items()))
                self.suggestions[uid] = dict(item,line=line)
            except (ValueError, KeyError, TypeError, OSError, HTTPException, StopIteration):
                pass
        proposal = self.suggestions.get(uid)
        visible = notes[-4:]
        if proposal and proposal["line"] not in [n["line"] for n in visible]:
            visible = [next(n for n in notes if n["line"]==proposal["line"]), *notes[-3:]]
        excerpt = "\n".join(f"#{n['line']} {n['date']} · {n['text']}" for n in visible)
        prompt = "AI unavailable. Choose manually."
        if proposal:
            label = LABELS[STATUSES.index(proposal["status"])]
            theme = " · "+proposal["theme"] if proposal["theme"] else ""
            prompt = (f"AI suggests {label}{theme} from #{proposal['line']}.\n"
                      f"{proposal['question']}\nSend confirm to accept the suggestion.")
        return (f"{uid}\n{excerpt}\n\n{prompt}\n"
                "Or choose 1 working, 2 out of work, 3 unclear, 4 unknown. "
                "Uses latest line unless specified, e.g. 1 9.")
