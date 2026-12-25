# Routing exception report

As of 2026-12-15 17:00.

**8 of 12 leads need attention.**

Tiers: A 7, B 2, C 1, HOLD 2

- Held, not routed: 2
- No region: 1
- Past SLA, no touch: 5
- SLA not checked: 1

| Lead | Exception | Detail | Fix |
|---|---|---|---|
| lead06@cedar.example | Held, not routed | missing: title | Fill the gap, then re-route |
| lead11@unlisted.example | Held, not routed | missing: company match | Fill the gap, then re-route |
| lead09@fern.example | No region | tier A, sent to revops-review | Add the country to a region |
| lead01@alder.example | Past SLA, no touch | waited 8.0h, SLA 1h, owner ae-na@yourco.com | Call within 1h, then personalised email |
| lead08@elm.example | Past SLA, no touch | waited 2.0h, SLA 1h, owner ae-na@yourco.com | Call within 1h, then personalised email |
| lead09@fern.example | Past SLA, no touch | waited 6.0h, SLA 1h, owner revops-review | Call within 1h, then personalised email |
| lead05@cedar.example | Past SLA, no touch | waited 33.0h, SLA 1h, owner ae-emea@yourco.com | Call within 1h, then personalised email |
| lead04@birch.example | Past SLA, no touch | waited 78.0h, SLA 24h, owner sdr-emea@yourco.com | SDR sequence, first touch within 24h |
| lead12@elm.example | SLA not checked | no created_at | Export the created timestamp |
