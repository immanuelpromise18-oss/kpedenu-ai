---
name: contact-finder
description: Ethically research publicly listed business contact info (websites, public emails, phones, contact pages, social handles) for prospective clients and customers.
---

## When to use
When the user wants to find real prospective clients, local/online businesses, churches, creators, or B2B customers and gather their publicly listed contact information.

## Steps
1. Clarify the niche, location/region, and ideal client profile.
2. Search public business listings, official company websites, Contact/About pages, and public social bios using `browser.extract` / web search.
3. Extract ONLY **publicly listed business contact info**: Business Name, Website, Public Email / Phone / Contact Page URL, Social Handles, and a specific 1-line personalization note.
4. Save the clean lead table to `docs/leads/<niche>-leads.md` (and/or CSV) via `fs.write`.
5. Draft personalized, helpful outreach messages — **never send automatically; always require Sentinel user approval before sending.**

## Pitfalls
- Strictly collect publicly listed business contact info only; never bypass logins, paywalls, or CAPTCHAs, and never send unsolicited mass spam.
