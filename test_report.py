import csv
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from report import prepare, report, suggest

samples = Path(__file__).parent / "samples"


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(csv=(samples/"register.csv").read_text(), notes=(samples/"updates.txt").read_text())
        self.batch = prepare(self.data)
        self.key = {r["graduate_id"]: dict(status=r["status"], line=int(r["source_line"]))
                    for r in csv.DictReader((samples/"expected.csv").read_text().splitlines())}

    def test_sample(self):
        self.assertEqual([x.split()[1] for x in self.batch["excluded"]], ["1","8","23","25"])
        self.assertEqual(report(self.batch, self.key), dict(total=20, working=12, known=16,
                         out=4, unclear=1, unknown=3, themes=[], rate=75, coverage=80, share=60))
        self.data["notes"] += "2026-04-03 | Y001 | I have no paid work today.\n"
        self.key["Y001"] = dict(status="out_of_work", line=26)
        self.assertEqual(report(prepare(self.data), self.key)["coverage"],85)

    def test_invalid_register(self):
        for line in ["Y001,2026-01-01,",",2026-01-01,","Y021,2026-02-31,","Y021,2026-02-01,"]:
            with self.assertRaises(ValueError):
                prepare(dict(self.data,csv=self.data["csv"]+line))

    def test_missing(self):
        batch = prepare(dict(csv='graduate_id,graduation_date\n"001",2026-01-01',notes="bad"))
        self.assertIsNone(report(batch,{"001":{"status":"unknown"}})["rate"])
        self.assertEqual(suggest(batch),{})

    def test_wrong_source(self):
        for line in [16,23,None,True]:
            self.key["Y001"]["line"] = line
            with self.assertRaises(ValueError):
                report(self.batch,self.key)

    @patch("report.build_opener")
    def test_model_source(self, opener):
        batch = dict(cases={"001":[dict(line=3,text="interview tomorrow")]})
        response = opener.return_value.open.return_value.__enter__.return_value
        for line in [3,4]:
            response.read.return_value = json.dumps({"response":json.dumps({
                "3":dict(line=line,status="out_of_work",question="Currently working?")})})
            if line == 3:
                self.assertEqual(suggest(batch)[3]["status"],"unclear")
            else:
                with self.assertRaises(ValueError):
                    suggest(batch)

    def test_empty_and_quoted(self):
        for raw in ("", "graduate_id,graduation_date\n"):
            with self.assertRaises(ValueError):
                prepare(dict(csv=raw, notes=""))
        batch = prepare(dict(csv='graduate_id,graduation_date\n"01,2",2026-01-01',
                             notes="2026-03-25 | 01,2 | Call: paid work"))
        self.assertEqual(batch["cases"]["01,2"][0]["line"], 1)

    @patch("report.build_opener")
    def test_conflicting_notes_and_bad_output(self, opener):
        batch = dict(cases={"002":[dict(line=1,text="Paid work"),dict(line=2,text="No paid job")]})
        response = opener.return_value.open.return_value.__enter__.return_value
        response.read.return_value = json.dumps({"response":"invalid"})
        with self.assertRaises(ValueError):
            suggest(batch)
        response.read.return_value = json.dumps({"response":json.dumps({
            "1":dict(line=1,status="working",question="Still working?")})})
        self.assertEqual(suggest(batch)[1]["status"], "unclear")
