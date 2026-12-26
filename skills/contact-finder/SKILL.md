---
name: contact-finder
description: Ethically research publicly listed business contact info (websites, public emails, phones, contact pages, social handles) for prospective clients and customers.
---

## When to use
When the user wants to find real prospective clients, local/online businesses, churches, creators, or B2B customers and gather their publicly listed contact information.

## Steps
1. Call `places.find_contacts` first with the requested `location`, `categories` (e.g., `["school", "church", "hospital", "clinic", "agency"]`), `without_website=true` (when targeting places without a website), and `require_contact=true`.
2. When checking specific official websites or public directories, use `web.fetch` (or `browser.extract`, which falls back to direct HTTP) to extract publicly listed emails, phones, and contact links. Do NOT open `google.com/search` in headless Chromium (it triggers bot CAPTCHAs).
3. Return ONLY **real, verified, publicly listed contact info** directly in chat as a clean Markdown table: Name, Category, Phone, Email, Address/Location, and Source URL.
4. Optionally save the verified lead table to `docs/leads/<niche>-leads.md` via `fs.write` when requested or when there are many rows.
5. **Only** draft outreach messages if the user asks for scripts/messages — never substitute scripts for requested real contacts, and never send automatically without Sentinel approval.

## Pitfalls
- NEVER fabricate, guess, or mask contact numbers (never output `030 222 xxxx`, `0244xxxxxx`, or placeholder entries).
- NEVER claim you are offline or queue an online task unless a live tool call actually fails with a network error.
- Strictly collect publicly listed business contact info only; never bypass logins, paywalls, or CAPTCHAs, and never send unsolicited mass spam.
