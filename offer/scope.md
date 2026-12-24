# CSV routing review: scope and delivery checklist

**You get ($399, fixed price):** one review of one anonymized lead CSV, a routing exception report ([sample, made-up data](sample/exception-report.md)) and a walkthrough call.

**Optional setup (quoted after the review):** the kit installed for your team with your scoring rules, regions, owners and SLAs, run once on your export, with a short handover.

**Not included:** CRM access or connectors, changes to your CRM, data cleaning or enrichment, deduplication, pipeline review, ongoing support.

## What you send

- Leads CSV: `email,first_name,last_name,title,source,created_at,last_touch`
- Companies CSV: `domain,company,industry,employees,country`
- Your tiers, regions, owners and response-time targets
- The export date and time

## Anonymize before sending

- Replace names with placeholders and the part of each email before `@` with `lead001`, `lead002`, …
- Replace each company domain and name with a placeholder, the same one in both files.
- Leave blank fields blank. Gaps are part of what the report finds.
- Delete phone numbers, notes and every other column.

## Format

- `created_at` and `last_touch`: `2026-12-15T09:00`, all in one time zone, no offset.
- `employees`: whole numbers, no commas.
- `country`: two-letter codes (`US`, `GB`, `IN`).

## What the report flags

- Held leads: blank first name or title, or no company match.
- Tier A and B leads whose country is in no region.
- Tier A and B leads past their response time with no touch.
- Tier A and B leads with no created time and no touch.

It does not measure how late a touched lead was touched, and it does not find duplicates. Scores come from fixed rules that match English words in job titles (`vp` matches, `vice president` does not until added).

## Delivery checklist

- [ ] Delivery date, payment and file-sharing method agreed in writing ($399 review)
- [ ] Files checked: anonymized, expected columns, formats above
- [ ] `icp.json` edited to the client's tiers, regions, owners, SLAs and title words (keep the copy outside this public repo)
- [ ] `python3 revops.py exceptions leads.csv --companies companies.csv --icp client-icp.json --now <export time> > exception-report.md`
- [ ] Spot-check five rows against the CSV by hand
- [ ] Never use `--ai` on client data without written permission (it sends text to Anthropic)
- [ ] Walkthrough call held, report sent
- [ ] Client files deleted on the agreed date
- [ ] Setup only, if bought: kit running on their machine, their rules loaded, one run on their export, handover done
