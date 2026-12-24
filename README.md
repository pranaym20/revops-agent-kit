# revops-agent-kit

**Three AI agents for revenue operations teams: lead routing, pipeline risk review, and SLA follow-ups with human approval.** Plain Python, zero dependencies, every decision explained. Runs as a CLI or as [Claude Code](https://claude.com/claude-code) skills.

[![ci](https://github.com/pranaym20/revops-agent-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/pranaym20/revops-agent-kit/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.9%2B-131009?logo=python&logoColor=D97706)
![deps](https://img.shields.io/badge/dependencies-0-D97706)
![license](https://img.shields.io/badge/license-MIT-131009)

> Built by a RevOps lead who ran these exact workflows for 350+ Salesforce users. The rules are the ones a good sales ops manager applies by hand every Monday. The kit just applies them every hour.

```
leads.csv ──► route ──► routed.csv ──► followups ──► you approve ──► audit.jsonl
                │                          │
          ICP score, tier,           leads past SLA,
          owner, handoff note        ranked, tasks proposed

opportunities.csv ──► risk ──► deal review (markdown) for the Monday pipeline call
```

## One example: lead routing

The bundled data/leads.csv contains an example record for Dana Reyes, a VP of Revenue Operations, with source "demo request". In the documented output, the rules score the lead 97 (Tier A), route it to the North America AE and set a 1-hour SLA. The score combines industry +20, company size +25, seniority +25, department +12 and source +15.

Try the bundled data:

    python revops.py route data/leads.csv > routed.csv

Scoring and routing are rule-based; --ai optionally rewrites notes and summaries. Follow-up tasks are proposed first and written only after approval.

## Why this exists

Most "AI for sales" tools are a black box: a score with no reason, an agent that writes to your CRM without asking. RevOps teams can't defend either one in a forecast call. This kit takes the opposite approach:

- **Rules decide, AI explains.** Scores and risk flags come from rules you can read in `icp.json` and `revops.py`. Claude only rewrites notes and summaries, and only if you pass `--ai`.
- **Every point has a reason.** `ICP industry Software +20; seniority 'vp' +25; source 'demo request' +15`.
- **Bad data is held, not guessed.** A lead that doesn't match a company goes to `HOLD`, never to a rep.
- **Nothing is written without a human.** The follow-up agent only proposes tasks. `--approve 1,3` is the single write path, and every write lands in an audit log.

## Quick start

```bash
git clone https://github.com/pranaym20/revops-agent-kit && cd revops-agent-kit
python revops.py route data/leads.csv > routed.csv
python revops.py risk data/opportunities.csv
python revops.py followups routed.csv
```

## The three agents

### 1. Lead routing: score, route, hand off

```
email,company,score,tier,region,owner,sla_hours
dana@northwind.io,Northwind Labs,97,A,NA,ae-na@yourco.com,1
marc@acmefreight.com,Acme Freight,81,A,EMEA,ae-emea@yourco.com,1
wei@quantra.ai,Quantra AI,67,B,APAC,sdr-apac@yourco.com,24
ghost@unknown-domain.net,,15,HOLD,UNMAPPED,revops-review,
jo@tinyshop.co,Tiny Shop,3,C,APAC,nurture,
```

Handoff note, written for the rep:

> Dana Reyes, VP Revenue Operations at Northwind Labs (Software, 850 employees, US). Tier A, score 97: ICP industry Software +20; 850 employees +25; seniority 'vp' +25; department 'revenue' +12; source 'demo request' +15. Next: Call within 1h, then personalised email.

Tune everything in `icp.json`: industry weights, company-size bands, seniority, source, tier thresholds, SLAs, and owners per region.

### 2. Pipeline risk: the Monday deal review, written for you

> **4 high-risk deals, $439,000 at risk.**
>
> | Deal | Owner | Stage | Amount | Risk | Why | Do this |
> |---|---|---|---|---|---|---|
> | OPP-102 Helix Bank | alex | Negotiation | $210,000 | High | close date has passed; no next step; no activity for 21 days; late stage without a decision maker; in Commit with open risks | Re-date or close-lost this week; Multi-thread to the economic buyer; Downgrade to Best Case until fixed |

Flags: passed close date, missing next step, no activity in 14+ days, too long in stage, late stage with no decision maker, Commit deals with open risks, large deals at risk. Add `--ai` for a three-bullet CRO summary.

### 3. Follow-ups: speed-to-lead with a human in the loop

```
[1] dana@northwind.io · tier A · waited 27.0h (SLA 1h) · owner ae-na@yourco.com
    proposed: task 'Call within 1h, then personalised email'
[4] wei@quantra.ai · tier B · waited 95.0h (SLA 24h) · owner sdr-apac@yourco.com
    proposed: task 'SDR sequence, first touch within 24h'

Nothing written. Re-run with --approve 1,2 to create tasks.
```

### Routing exception report

`python revops.py exceptions leads.csv --companies companies.csv` lists the held leads, plus tier A and B leads that matched no region or passed their response time untouched. See a [sample on made-up data](offer/sample/exception-report.md).

**Want it run for you?** [One anonymized CSV review ($399), with optional setup quoted after the review](https://pranaym20.github.io/csv-review.html). [Scope and checklist](offer/scope.md).

## Use it from Claude Code

Open Claude Code in the repo. The skills in `.claude/skills/` load automatically, so you can just ask:

- *"Route these leads"* and paste a list
- *"Which deals are slipping this quarter?"*
- *"Who needs a follow-up today?"*

Claude runs the agent, shows you the result, and asks before creating any task.

## Connect your CRM

The agents read CSV, so any Salesforce report, HubSpot export, or Apollo list works today. Column names are in each skill file. Direct Salesforce and HubSpot connectors are on the roadmap; open an issue if you need one first.

## Roadmap

- [ ] Salesforce and HubSpot read connectors
- [ ] Slack and Microsoft Teams alerts for high-risk deals
- [ ] Territory and round-robin routing
- [ ] Win/loss pattern summary from closed deals

## About

Built by **[Pranay Mishra](https://github.com/pranaym20)**, a digital transformation and RevOps consultant. I help revenue teams replace manual sales operations with systems like this one. **[Book a free 15-minute call](https://cal.com/pranaymishra/ai-gtm)** if you want it wired into your stack.

If this saved you a Monday afternoon, a ⭐ helps other RevOps teams find it.

MIT licensed.
