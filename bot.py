"""One fictional cohort per conversation. No network transport here."""
import csv
import io
import re
from http.client import HTTPException
from pathlib import Path

from programme import Programme
from report import prepare, report, suggest, STATUSES

HELP = """Impact Analysis • Synthetic data only
Send a programme update in plain language, then ask for this month's impact report or PDF.
For graduate tracking, start with a CSV or sample. Reset clears saved updates."""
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
    c.setTitle("Impact Analysis | "+sections[0][0])
    c.setFillColorRGB(.04,.35,.29)
    c.setFont("Helvetica-Bold",11)
    c.drawString(46,790,"IMPACT ANALYSIS     /     FICTIONAL SAMPLE")
    from reportlab.lib.utils import simpleSplit
    for size in (12,11,10,9):
        layout = [(heading, [part for line in lines for part in simpleSplit(line,"Helvetica",size,500)])
                  for heading,*lines in sections]
        if sum(32 + len(lines)*(size+4) for _,lines in layout) <= 680:
            break
    else:
        return "This report exceeds one page. Use the text report to review all updates."
    y = 746
    for title, lines in layout:
        c.setFont("Helvetica-Bold",20 if y == 746 else 15)
        c.drawString(46,y,title)
        c.setFont("Helvetica",size)
        for line in lines:
            y -= size+4
            c.drawString(46,y,line)
        y -= 32
    c.save()
    return buffer.getvalue()


class Chat:
    def __init__(self):
        self.data = None
        self.batch = None
        self.programme = Programme()
        self.pending = None
        self.decisions = {}
        self.suggestions = {}

    def receive(self, text="", register=None):
        text = text.strip()
        cmd = text.lower()
        if text.startswith("graduate_id,"):
            register = text
        if register is not None or cmd == "sample":
            if self.batch or self.programme.notes:
                return "A report is open. Send reset cohort to clear it before replacing it."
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
            return "Cleared. Send a programme update, a graduate CSV or sample."
        if cmd in ("help","hi","start","hello",""):
            return HELP
        query = " ".join(cmd.rstrip(" .!?").split())
        query = re.sub(r"^(?:(?:can|could|would) you |please )+", "", query)
        glance = re.match(
            r"^(?:(?:give me|gimme|show me|send me|share|provide) )?"
            r"(?:(?:a|an|the|quick|brief|short|my) )*"
            r"(?:glance|summary|overview|recap|summari[sz]e|sum up|what (?:did i|have i) sen[dt])\b", query)
        request = re.fullmatch(
            r"(?:(?:generate|create|show|send|give|prepare)(?: me)? )?"
            r"(?:(?:this month['’]s|monthly|the|my|a|an|programme|impact|pdf) )*(?:report|pdf)",
            query)
        if request or glance:
            if self.programme.notes:
                sections = self.programme.sections()
            elif self.batch:
                decisions = {uid:self.decisions.get(uid, {"status":"unknown"}) for uid in self.batch["cases"]}
                sections = summary(self.batch, decisions)
            else:
                return "No updates saved yet. Send your first field message, then ask for a report."
            if glance and self.programme.notes:
                return self.programme.glance()
            if "pdf" in cmd:
                return pdf_bytes(sections)
            return "\n\n".join("\n".join(section) for section in sections)+"\n\nSend pdf for a copy."
        if not self.batch:
            if cmd in ("review", "next", "confirm") or cmd.startswith("review ") or "|" in text:
                return "For graduate reviews, load a CSV or sample first. For programme notes, send plain text and then report."
            if text.endswith("?") or re.match(r"^(?:how|what|why|when|where|gimme|tell me|show me|give me)\b",query):
                return "I didn't save this as a field update. Try summary, report or PDF."
            return self.programme.add(text)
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
