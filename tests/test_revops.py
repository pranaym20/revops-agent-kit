import json, sys, tempfile, unittest
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import revops  # noqa: E402

ICP = json.loads((ROOT / "icp.json").read_text())
COMPANIES = revops.read_csv(ROOT / "data/companies.csv")
LEADS = revops.read_csv(ROOT / "data/leads.csv")
OPPS = revops.read_csv(ROOT / "data/opportunities.csv")
TODAY = date(2026, 10, 3)
NOW = datetime(2026, 10, 3, 12, 0)


class Route(unittest.TestCase):
    def setUp(self):
        self.rows = {r["email"]: r for r in revops.route(LEADS, COMPANIES, ICP)}

    def test_senior_icp_demo_request_is_tier_a_to_regional_ae(self):
        r = self.rows["dana@northwind.io"]
        self.assertEqual((r["tier"], r["owner"]), ("A", "ae-na@yourco.com"))

    def test_off_icp_goes_to_nurture(self):
        self.assertEqual(self.rows["jo@tinyshop.co"]["owner"], "nurture")

    def test_unknown_company_is_held_for_review_not_routed(self):
        r = self.rows["ghost@unknown-domain.net"]
        self.assertEqual((r["tier"], r["owner"]), ("HOLD", "revops-review"))
        self.assertIn("company match", r["missing"])

    def test_every_point_is_explained(self):
        for r in self.rows.values():
            if r["score"]:
                self.assertIn("+", r["handoff_note"])


class Risk(unittest.TestCase):
    def test_passed_close_date_and_no_decision_maker_is_high(self):
        opp = next(o for o in OPPS if o["id"] == "OPP-102")
        reasons = [f[1] for f in revops.assess(opp, TODAY)]
        self.assertTrue(any("has passed" in r for r in reasons))
        self.assertIn("late stage without a decision maker", reasons)

    def test_healthy_deal_has_no_flags(self):
        opp = next(o for o in OPPS if o["id"] == "OPP-101")
        self.assertEqual(revops.assess(opp, TODAY), [])

    def test_report_totals_high_risk_amount(self):
        self.assertIn("$439,000 at risk", revops.risk_report(OPPS, TODAY))


class Followups(unittest.TestCase):
    def setUp(self):
        routed = revops.route(LEADS, COMPANIES, ICP)
        self.routed = [{k: str(v) for k, v in r.items()} for r in routed]

    def test_touched_and_nurture_leads_are_not_overdue(self):
        emails = {r["email"] for r in revops.overdue(self.routed, NOW)}
        self.assertNotIn("marc@acmefreight.com", emails)  # already touched
        self.assertNotIn("jo@tinyshop.co", emails)        # nurture

    def test_nothing_is_written_without_approval(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "audit.jsonl"
            revops.followups(self.routed, NOW, approve=(), log=log)
            self.assertFalse(log.exists())
            revops.followups(self.routed, NOW, approve=(1,), log=log)
            entry = json.loads(log.read_text().splitlines()[0])
            self.assertEqual(entry["action"], "create_task")


class Exceptions(unittest.TestCase):
    def test_committed_sample_report_is_real_kit_output(self):
        d = ROOT / "offer/sample"
        report = revops.exception_report(revops.read_csv(d / "leads.csv"), revops.read_csv(d / "companies.csv"),
                                         ICP, datetime(2026, 12, 15, 17, 0))
        self.assertEqual(report + "\n", (d / "exception-report.md").read_text())

    def test_repeated_email_is_judged_row_by_row(self):
        lead = {"email": "a@x.example", "first_name": "A", "title": "VP Sales", "source": "demo request",
                "created_at": "2026-12-14T09:00", "last_touch": ""}
        co = {"domain": "x.example", "industry": "Software", "employees": "500", "country": "US"}
        report = revops.exception_report([lead, {**lead, "last_touch": "2026-12-14T09:30"}], [co], ICP,
                                         datetime(2026, 12, 15, 17, 0))
        self.assertIn("**1 of 2 leads", report)
        self.assertEqual(report.count("| Past SLA, no touch |"), 1)

    def test_excel_bom_does_not_break_column_names(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "leads.csv"
            p.write_text("email\na@b.example\n", encoding="utf-8-sig")
            self.assertIn("email", revops.read_csv(p)[0])


if __name__ == "__main__":
    unittest.main()
