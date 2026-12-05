# Non-functional Requirement Catalog

Read this at block 5 of discovery, when the user has no numbers for non-functional requirements.
Propose a draft from the project's nature (platform, data sensitivity, scale, who runs it), mark
every drafted row `Assumed` with its reason, and let the user accept, change or drop each one.
A category that does not apply gets one row saying so; never fill a category to fill the table.

Ask first: "Are any targets already fixed (response time, uptime, concurrent users, a security
standard, a law)?" Only draft what is still missing.

| Category | What to settle | Typical draft and when it fits |
|----------|----------------|--------------------------------|
| Performance | Response time of the main screens and APIs, batch windows, peak load | "Main screens respond in under 2 s at the expected peak" for an ordinary business web app; tighter for consumer checkout or search |
| Capacity and scale | Users, concurrent users, data volume now and in 3 years | Ask the customer's own numbers; draft from today's volume x 3 when they have none |
| Availability | Business hours vs 24/7, acceptable downtime, maintenance windows | "Business hours, planned maintenance announced 3 days ahead" for an internal tool; "99.9% monthly" only when sales or customers depend on it |
| Security | Authentication, roles, encryption in transit and at rest, audit log, password rules | "TLS everywhere, passwords hashed, admin actions logged" whenever personal or payment data is handled |
| Privacy and legal | Personal data handled, the laws that apply (e.g. APPI, GDPR, local tax rules), consent, retention | Draft from the data and the countries of the users; always marked for customer confirmation |
| Data | Backup frequency, restore time, retention and deletion, migration from the old system | "Daily backup kept 30 days, restore within 1 business day" for ordinary business data |
| Compatibility | Browsers, OS and device versions, screen sizes, languages | "Latest two versions of Chrome, Safari, Edge; phone and desktop widths" for a web app |
| Accessibility | Target level, if any | "WCAG 2.2 AA" for public or government-facing sites; ask otherwise |
| Operability | Who runs it, monitoring and alerts, logs, admin tooling, support hours | Ask who operates it after delivery; draft "error alerts to the operating team" at minimum |
| Maintainability | Hand-over, documentation, tech the customer's team can maintain | Ask whether the customer's team takes it over; that drives stack and documentation |

## Presenting a draft

One line per category, with the reason tied to this project:

> No targets fixed yet. Since shop owners and their customers' addresses are stored, I propose
> for Security: "TLS everywhere, passwords hashed, admin actions logged" (Assumed, needs customer
> confirmation). Accept, change or drop?
