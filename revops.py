#!/usr/bin/env python3
"""revops-agent-kit: lead routing, pipeline risk and follow-up agents for RevOps teams.

Zero dependencies. Every decision is rule-based and explained, so it can be audited.
Pass --ai to have Claude rewrite notes and summaries (needs ANTHROPIC_API_KEY).

  python revops.py route     data/leads.csv           > routed.csv
  python revops.py risk      data/opportunities.csv   > risk.md
  python revops.py followups routed.csv [--approve 1,3]
  python revops.py exceptions leads.csv --companies companies.csv > exceptions.md
"""
import argparse, csv, json, os, sys, urllib.request
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).parent


# ---------- shared ----------

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:  # Excel exports start with a BOM
        return list(csv.DictReader(f))


def write_csv(rows, out=sys.stdout):
    if not rows:
        return
    w = csv.DictWriter(out, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)


def ask_claude(prompt, model="claude-haiku-4-5-20251001"):
    """Optional AI layer. Rules decide; Claude only rewrites the explanation."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        sys.exit("--ai needs ANTHROPIC_API_KEY")
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({"model": model, "max_tokens": 400,
                         "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["content"][0]["text"].strip()


# ---------- 1. lead routing ----------

def score_lead(lead, company, icp):
    """Return (score, reasons). Each point is traceable to an ICP rule."""
    score, reasons = 0, []
    pts = icp["industries"].get(company.get("industry", ""), 0)
    if pts:
        score += pts; reasons.append(f"ICP industry {company['industry']} +{pts}")
    emp = int(company.get("employees") or 0)
    for lo, hi, p in icp["employee_bands"]:
        if lo <= emp <= hi:
            score += p; reasons.append(f"{emp} employees +{p}"); break
    title = lead.get("title", "").lower()
    words = title.replace(",", " ").split()
    for kw, p in icp["titles"].items():  # first (most senior) match wins
        if kw in words:
            score += p; reasons.append(f"seniority '{kw}' +{p}"); break
    for kw, p in icp["departments"].items():
        if kw in title:
            score += p; reasons.append(f"department '{kw}' +{p}"); break
    pts = icp["sources"].get(lead.get("source", "").lower(), 0)
    if pts:
        score += pts; reasons.append(f"source '{lead['source']}' +{pts}")
    return score, reasons


def tier_for(score, icp):
    return "A" if score >= icp["tiers"]["A"] else "B" if score >= icp["tiers"]["B"] else "C"


def region_for(country, icp):
    return next((r for r, cs in icp["regions"].items() if country in cs), "UNMAPPED")


def route(leads, companies, icp, ai=False):
    by_domain = {c["domain"]: c for c in companies}
    out = []
    for lead in leads:
        domain = lead["email"].split("@")[-1].lower()
        co = by_domain.get(domain, {})
        missing = [f for f in ("first_name", "title") if not lead.get(f)]
        if not co:
            missing.append("company match")
        score, reasons = score_lead(lead, co, icp)
        tier = tier_for(score, icp)
        region = region_for(co.get("country", ""), icp)
        owners = icp["owners"][tier]
        owner = owners.get(region) or owners.get("*") or "revops-review"
        if missing:  # never auto-route a lead we can't explain
            owner, tier = "revops-review", "HOLD"
        sla = icp["sla_hours"].get(tier, "")
        action = {"A": f"Call within {sla}h, then personalised email",
                  "B": f"SDR sequence, first touch within {sla}h",
                  "C": "Add to nurture track",
                  "HOLD": "Fix data, then re-route"}[tier]
        name = f"{lead.get('first_name', '')} {lead.get('last_name', '')}".strip() or lead["email"]
        note = (f"{name}, {lead.get('title') or 'unknown title'} at {co.get('company', domain)}"
                f" ({co.get('industry', '?')}, {co.get('employees', '?')} employees, {co.get('country', '?')})."
                f" Tier {tier}, score {score}: {'; '.join(reasons) or 'no ICP signals'}. Next: {action}.")
        if ai and tier in ("A", "B"):
            note = ask_claude("Rewrite this lead handoff note for a sales rep in 2 sentences, "
                              "keep every fact, add one opening angle:\n" + note)
        out.append({"email": lead["email"], "company": co.get("company", ""), "score": score,
                    "tier": tier, "region": region, "owner": owner, "sla_hours": sla,
                    "created_at": lead.get("created_at", ""), "last_touch": lead.get("last_touch", ""),
                    "missing": ", ".join(missing), "next_action": action, "handoff_note": note})
    return sorted(out, key=lambda r: -r["score"])


# ---------- 2. pipeline risk ----------

STAGE_MAX_DAYS = {"Qualification": 21, "Discovery": 30, "Proposal": 21, "Negotiation": 14}


def assess(opp, today):
    """Return list of (points, reason, action). Rules mirror a manager's pipeline review."""
    d = lambda s: date.fromisoformat(s) if s else None
    flags = []
    close, entered, last = d(opp["close_date"]), d(opp["stage_entered"]), d(opp["last_activity"])
    amount = float(opp["amount"] or 0)
    if close and close < today:
        flags.append((40, f"close date {close} has passed", "Re-date or close-lost this week"))
    if not opp["next_step"].strip():
        flags.append((20, "no next step", "Book a dated next step with the buyer"))
    if last and (today - last).days > 14:
        flags.append((20, f"no activity for {(today - last).days} days", "Rep to re-engage today"))
    limit = STAGE_MAX_DAYS.get(opp["stage"])
    if entered and limit and (today - entered).days > limit:
        flags.append((15, f"{(today - entered).days} days in {opp['stage']} (norm {limit})",
                      "Inspect in deal review"))
    if opp["stage"] in ("Proposal", "Negotiation") and opp["decision_maker"].lower() != "yes":
        flags.append((20, "late stage without a decision maker", "Multi-thread to the economic buyer"))
    if opp["forecast_category"] == "Commit" and flags:
        flags.append((10, "in Commit with open risks", "Downgrade to Best Case until fixed"))
    if amount >= 150000 and flags:
        flags.append((10, f"large deal (${amount:,.0f})", "Manager joins next call"))
    return flags


def risk_report(opps, today, ai=False):
    rows = []
    for o in opps:
        flags = assess(o, today)
        pts = sum(f[0] for f in flags)
        level = "High" if pts >= 50 else "Medium" if pts >= 20 else "Low"
        rows.append({**o, "risk": level, "points": pts,
                     "reasons": "; ".join(f[1] for f in flags) or "healthy",
                     "actions": "; ".join(dict.fromkeys(f[2] for f in flags)) or "keep going"})
    rows.sort(key=lambda r: -r["points"])
    at_risk = sum(float(r["amount"]) for r in rows if r["risk"] == "High")
    lines = [f"# Pipeline risk review: {today}", "",
             f"**{sum(r['risk'] == 'High' for r in rows)} high-risk deals, ${at_risk:,.0f} at risk.**", "",
             "| Deal | Owner | Stage | Amount | Risk | Why | Do this |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} {r['account']} | {r['owner']} | {r['stage']} | ${float(r['amount']):,.0f} "
                     f"| {r['risk']} | {r['reasons']} | {r['actions']} |")
    owners = {}
    for r in rows:
        if r["risk"] == "High":
            owners.setdefault(r["owner"], []).append(r["id"])
    lines += ["", "## By owner", *[f"- **{o}**: {', '.join(ids)}" for o, ids in owners.items()]]
    report = "\n".join(lines)
    if ai:
        report += "\n\n## Executive summary\n" + ask_claude(
            "Write a 3-bullet executive summary of this pipeline review for a CRO. "
            "Use only facts in the table:\n" + report)
    return report


# ---------- 3. follow-ups with human approval ----------

def overdue(routed, now):
    """Leads past their SLA with no touch, ranked by score."""
    due = []
    for r in routed:
        if r["tier"] not in ("A", "B") or r["last_touch"] or not r["created_at"]:
            continue
        hours = (now - datetime.fromisoformat(r["created_at"])).total_seconds() / 3600
        if hours > float(r["sla_hours"]):
            due.append({**r, "hours_waiting": round(hours, 1)})
    return sorted(due, key=lambda r: (-int(r["score"]), -r["hours_waiting"]))


def followups(routed, now, approve=(), log=HERE / "audit.jsonl"):
    due = overdue(routed, now)
    lines = []
    for i, r in enumerate(due, 1):
        lines.append(f"[{i}] {r['email']} · tier {r['tier']} · waited {r['hours_waiting']}h "
                     f"(SLA {r['sla_hours']}h) · owner {r['owner']}\n    proposed: task '{r['next_action']}'")
    if not due:
        lines.append("No leads past SLA.")
    picked = [due[i - 1] for i in approve if 0 < i <= len(due)]
    if picked:  # the only write path, and it needs explicit approval
        with open(log, "a") as f:
            for r in picked:
                f.write(json.dumps({"at": now.isoformat(), "action": "create_task", "lead": r["email"],
                                    "owner": r["owner"], "task": r["next_action"]}) + "\n")
        lines.append(f"\nApproved {len(picked)} task(s), logged to {log}.")
    elif due:
        lines.append("\nNothing written. Re-run with --approve 1,2 to create tasks.")
    return "\n".join(lines)


# ---------- 4. routing exception report ----------

def exception_report(leads, companies, icp, now):
    """Every lead that routing could not place, or placed and nobody touched in time."""
    rows = route(leads, companies, icp)
    found, attention = [], 0  # found: (lead, exception, detail, fix)
    for r in rows:
        before = len(found)
        if r["tier"] == "HOLD":
            found.append((r["email"], "Held, not routed", f"missing: {r['missing']}", "Fill the gap, then re-route"))
        elif r["tier"] in ("A", "B"):
            if r["region"] == "UNMAPPED":
                found.append((r["email"], "No region", f"tier {r['tier']}, sent to {r['owner']}",
                              "Add the country to a region"))
            if not r["created_at"] and not r["last_touch"]:
                found.append((r["email"], "SLA not checked", "no created_at", "Export the created timestamp"))
            for o in overdue([r], now):  # per row: exports can repeat an email
                found.append((r["email"], "Past SLA, no touch",
                              f"waited {o['hours_waiting']}h, SLA {r['sla_hours']}h, owner {r['owner']}", r["next_action"]))
        attention += len(found) > before
    cell = lambda v: str(v).replace("|", "/").replace("\n", " ")
    counts = {}
    for f in found:
        counts[f[1]] = counts.get(f[1], 0) + 1
    tiers = [r["tier"] for r in rows]
    lines = ["# Routing exception report", "", f"As of {now.isoformat(sep=' ', timespec='minutes')}.", "",
             f"**{attention} of {len(rows)} leads need attention.**", "",
             "Tiers: " + ", ".join(f"{t} {tiers.count(t)}" for t in ("A", "B", "C", "HOLD")), "",
             *[f"- {name}: {n}" for name, n in sorted(counts.items())]]
    if found:
        lines += ["", "| Lead | Exception | Detail | Fix |", "|---|---|---|---|",
                  *["| " + " | ".join(map(cell, f)) + " |" for f in sorted(found, key=lambda f: f[1])]]
    return "\n".join(lines)


# ---------- CLI ----------

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("route", help="score, route and write handoff notes for inbound leads")
    r.add_argument("leads"); r.add_argument("--companies", default=HERE / "data/companies.csv")
    r.add_argument("--icp", default=HERE / "icp.json"); r.add_argument("--ai", action="store_true")
    k = sub.add_parser("risk", help="flag risky deals and write a manager review")
    k.add_argument("opportunities"); k.add_argument("--today", default=date.today().isoformat())
    k.add_argument("--ai", action="store_true")
    f = sub.add_parser("followups", help="list leads past SLA; create tasks only with --approve")
    f.add_argument("routed"); f.add_argument("--now", default=datetime.now().isoformat(timespec="minutes"))
    f.add_argument("--approve", default="", help="comma-separated numbers from the list, e.g. 1,3")
    e = sub.add_parser("exceptions", help="report leads that were held, unmapped or left past SLA")
    e.add_argument("leads"); e.add_argument("--companies", default=HERE / "data/companies.csv")
    e.add_argument("--icp", default=HERE / "icp.json")
    e.add_argument("--now", default=datetime.now().isoformat(timespec="minutes"))
    a = p.parse_args(argv)

    if a.cmd == "route":
        icp = json.loads(Path(a.icp).read_text())
        write_csv(route(read_csv(a.leads), read_csv(a.companies), icp, a.ai))
    elif a.cmd == "exceptions":
        icp = json.loads(Path(a.icp).read_text())
        print(exception_report(read_csv(a.leads), read_csv(a.companies), icp, datetime.fromisoformat(a.now)))
    elif a.cmd == "risk":
        print(risk_report(read_csv(a.opportunities), date.fromisoformat(a.today), a.ai))
    else:
        ids = [int(x) for x in a.approve.split(",") if x.strip()]
        print(followups(read_csv(a.routed), datetime.fromisoformat(a.now), ids))


if __name__ == "__main__":
    main()
