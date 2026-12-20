"""Checks shared by the review panel, charts and report generator."""

import csv
import io
import re
from collections import defaultdict

COUNT = re.compile(r"(?<![\w.\-])\d+(?:,\d{3})*(?:\.\d+)?%?(?!\w)")
CITE = re.compile(r"\[(\d+)\]")
METRICS = {
    "Attendance": r"attended|attendance|attendees|present|participants attended",
    "Registration": r"registered|registration|registrations|enrolled",
    "Accounts opened": r"(?:bank )?accounts opened|opened accounts",
    "Recipients": r"recipients|children reached|beneficiaries",
    "Kits distributed": r"kits distributed|distributed kits",
}


def normal(text):
    return " ".join(text.casefold().split()).strip(" .!")


def numbers(text):
    return {n.replace(",", "") for n in COUNT.findall(text)}


def register(text):
    """Extract counts only from recognised columns. Retain the original row number."""
    facts = []
    repeats = []
    seen = {}
    columns = {}
    id_column = None
    labels = []
    for line, row in enumerate(csv.reader(io.StringIO(text)), 1):
        cells = [normal(c.replace("_", " ")) for c in row]
        metrics = {
            i: metric
            for i, cell in enumerate(cells)
            for metric, pattern in METRICS.items()
            if re.fullmatch(pattern, cell)
        }
        identifiers = [
            i
            for i, c in enumerate(cells)
            if c in ("participant id", "beneficiary id", "student id", "member id")
        ]
        if metrics or identifiers:
            id_column = identifiers[0] if identifiers else None
            columns = metrics
            labels = [
                i
                for i, c in enumerate(cells)
                if c in ("village", "location", "event", "workshop", "programme", "date", "site")
            ]
            continue
        if (not columns and id_column is None) or not any(cells):
            continue
        key = tuple(cells)
        if id_column is not None and id_column < len(cells) and cells[id_column]:
            key = (cells[id_column], *(cells[i] for i in labels if i < len(cells)))
        if key in seen:
            repeats.append((seen[key], line))
            continue
        seen[key] = line
        scope = " ".join(row[i].strip() for i in labels if i < len(row))
        for i, metric in columns.items():
            if i < len(row) and re.fullmatch(r"\d{1,9}", row[i].strip()):
                facts.append({"scope": scope, "metric": metric, "count": int(row[i]), "line": line})
    return facts, repeats


def checked_facts(text, candidates):
    facts = []
    for item in candidates if isinstance(candidates, list) else []:
        if not isinstance(item, dict):
            continue
        scope, metric, count = (item.get(k) for k in ("scope", "metric", "count"))
        quote = item.get("quote")
        if (
            isinstance(quote, str)
            and quote in text
            and isinstance(scope, str)
            and normal(scope) in normal(text)
            and isinstance(metric, str)
            and 0 < len(metric) <= 50
            and type(count) is int
            and 0 <= count < 10**9
            and str(count) in numbers(quote)
        ):
            facts.append({"scope": scope, "metric": metric, "count": count, "quote": quote})
    return facts


def issues(rows):
    warnings = defaultdict(list)
    seen = {}
    groups = defaultdict(list)
    for r in rows:
        if not r["evidence"] or r["status"] == "excluded":
            continue
        key = r["period"], normal(r["effective"].removeprefix(r["name"] + "\n"))
        idx = r["id"]
        if key in seen:
            warnings[idx].append(f"Same update as [{seen[key]}]. Exclude this copy?")
        seen.setdefault(key, idx)
        for a, b in r["repeats"][:3]:
            warnings[idx].append(f"Rows {a} and {b} match. Are these separate records?")
        for f in r["facts"]:
            k = r["period"], normal(f["scope"]), normal(f["metric"])
            groups[k].append((idx, f["count"]))
    for (_, place, metric), entries in groups.items():
        if len(entries) < 2:
            continue
        title = "Possible duplicate" if len({v for _, v in entries}) == 1 else "Conflicting counts"
        detail = ", ".join(f"{v} [{i}]" for i, v in entries[:5])
        for i in {i for i, _ in entries}:
            warnings[i].append(
                f"{title} for {place or 'unspecified event'} · {metric} — {detail}. Which records belong together?"
            )
    return warnings


def validate(text, sources):
    """Reject uncited figures or figures absent from their cited source."""
    for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
        refs = CITE.findall(sentence)
        if any(k not in sources for k in refs):
            return False
        figures = numbers(CITE.sub("", sentence))
        if not figures.issubset(set().union(*(numbers(sources[k]) for k in refs))):
            return False
    return True
