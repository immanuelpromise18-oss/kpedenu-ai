# Accio Work — REA Reverse-Engineering & Public Docs Study

**Target:** `https://www.accio.com/work/app` & `https://www.accio.com/work/doc` (`@ali/buyer-agent/2.2.494` + `@g/accio-phoenix/acciowork-home/0.0.327`)  
**Tooling:** Local `rea@7.0.0` (`analyze-javascript-application`, static inert-text parsing) + public browser exploration (no login or auth gate bypassed)  
**Date:** 2026-12-26

---

## 1. REA Evidence Summary (Shipped Web Bundles)

- **Parent Evidence ID:** `ev_34bfc9a692b7cf905b1ba4121ba88b5fab33242684874da15eed3194c8b8e2e0`
- **Summary View Evidence ID:** `ev_81cc84de0500c048e21727d635f361053ee836d67b63fb695e0411e16c743789`
- **Artifact Root SHA-256:** `e97e2674dada5015b527c9f5a78890586244f51cbe636da23a25a91e21a40b8a`
- **Files Analyzed (7 public JS bundles, `7,717,794` bytes, `0` parse failures):**
  - `acciowork_home_index.js` (`7,706,170` bytes — contains inline public docs & homepage app)
  - `RteBdw_6.js` (`2,903` bytes), `DqdYrFyY.js` (`2,791` bytes), `BC1cE62L.js` (`2,425` bytes), `BbxAiy38.js` (`1,993` bytes), `Dq50aRg1.js` (`831` bytes), `CeqhTUN6.js` (`681` bytes)
- **AST & Static Findings:** `380,229` visited AST nodes, `762` static findings, `11` sender validation observations.
- **Public `mtop.*` API Endpoints Observed in `acciowork_home_index.js` (12):**
  - `mtop.alibaba.icbu.buyeragent.file.{pre,prepare,after}`
  - `mtop.alibaba.icbu.buyeragent.file.nologin.{pre,prepare,after}`
  - `mtop.alibaba.intl.buyeragent.homepage.cookie.{detail.read,popup.read,write}`
  - `mtop.alibaba.intl.buyeragent.user.account.subscription.current`
  - `mtop.alibaba.phoenix.resource.{query,compose.query}`
- **Observed Public Docs Keywords inside `acciowork_home_index.js`:**
  - `agent-core` (473), `MEMORY.md` (404), `SOUL.md` (299), `SEO` (245), `Team Lead` (93), `Reviewer` (89), `create_agent` (63), `Sourcing Expert` (52), `Shopify Dropshipper` (27), `Product Manager` (27), `task-dispatch` (18), `Financial Expert` (10).
- **Evidence Bundle Retained Locally (51.1 MB):** session scratch `accio_rea/accio_evidence.json` (not committed).

### Static Analysis Limitations & Unknowns (Explicit)
- Bundle JavaScript and HTML were parsed as **inert text**; bootstrap code was never executed.
- `graph.coverage.status` and `semantic_graph.coverage.status` are `partial` (`21,224` semantic unknowns retained; alias-selection expansion bounded at `512` states; per-file node/unknown ceilings reached on `acciowork_home_index.js`).
- Authenticated workspace pages (`/work/app/agents`, `/work/app/plugins`, `/work/app/channels`) and server-side tool implementations were behind login and were **not** inspected.

---

## 2. Public Documentation Architecture Findings

Observed from public pages under `https://www.accio.com/work/doc?slug=...` (`quickstart`, `create-agent-guide`, `agent-team-guide`, `agent-tools-guide`, `agent-core-design`, `agent-memory-guide`, `connectors-guide`, `skills-guide`, `automations-guide`):

- **Multi-Agent Team Lead (TL) Model:** 1 Team Lead + up to 9 specialist members; TL decomposes goals into shared tasks (`Pending → In Progress → Completed`) and dispatches work in parallel (`task-dispatch`).
- **7 Built-in Agent Templates:** `Daily Assistant`, `Coder`, `Reviewer` (read-only Minimal preset), `E-commerce Expert`, `Shopify Dropshipper`, `Product Manager`, `Financial Expert`.
- **Additional Public Role Experts:** `Accio Sourcing Expert`, `Design Expert`, `Social Media Expert`, `SEO & GEO Specialist`, `Deal Negotiation Expert`, `HR & Logistics workflows`.
- **4 Capability Presets:** `Standard`, `Full`, `Minimal (Read-only)`, and `TL` (`create_agent`, `task-dispatch`, invite/remove).
- **28 Workspace Categories:** covering Product Sourcing, Image Processing, Documents, Data Analysis, Trend Discovery, Marketing Visuals, Presentations, Inquiry & Negotiation, Logistics, Branding, Store Decoration, Landing Page, Dashboard, Blog, Finance, and HR Workflow.
- **Agent Core & Memory:** `SOUL.md`, `IDENTITY.md`, `AGENTS.md`, `MEMORY.md`, `USER.md`, `TOOLS.md`, `diary/`, `skills/`, plus local SQLite and progressive permissions (`allow` / `ask` / `deny` + audit trail).
- **Connectors & Channels:** MCP tools + plugins (`Gmail`, `GitHub`, `X`, `LinkedIn`, `Instagram`, planned Drive/Calendar/Slack/Notion/Linear/Shopify) and IM channels (`Telegram`, `Discord`, `DingTalk`, `Lark`, `WeChat`).

---

## 3. Mapping to Openskill Agent (`18 → 28 Specialists`)

Openskill Agent already covered general assistance, planning, research, data analysis, software engineering, security, social media marketing, client/contact finding, brand design, video editing, video learning, legal counsel, compliance, and music/DAW production (18 specialists).

To match Accio Work's complete business-team roster (without copying any proprietary code or Alibaba-locked cloud endpoints), we added **10 new specialists + 10 matching `SKILL.md` playbooks**, integrated directly with Openskill Agent's **Claude Duet Hub** (`plan.update`, `draft.create`, `job.create`, MCP connectors, and progressive Trust Levels):

| # | Agent ID | Name | Skill | Accio Work Equivalent |
|---|---|---|---|---|
| 1 | `team-lead` | Team Lead (Coordinator) | `multi-agent-team-lead` | Agent Group Team Lead (TL) |
| 2 | `sourcing-expert` | Product Sourcing Expert | `product-sourcing` | Accio Sourcing Expert |
| 3 | `ecommerce-expert` | E-Commerce Expert | `ecommerce-operations` | E-commerce Expert / Marketplace |
| 4 | `shopify-dropshipper` | Shopify & Store Builder | `shopify-store-builder` | Shopify Dropshipper / Store Builder |
| 5 | `deal-negotiator` | Deal Negotiation Expert | `deal-negotiation` | Deal Negotiation Expert |
| 6 | `product-manager` | Product Manager | `product-management` | Product Manager |
| 7 | `financial-expert` | Financial Expert | `financial-modeling` | Financial Expert |
| 8 | `code-reviewer` | Code & Document Reviewer | `code-document-review` | Reviewer (read-only Minimal preset) |
| 9 | `seo-geo-specialist` | SEO & GEO Specialist | `seo-geo-growth` | SEO & GEO Specialist |
| 10 | `hr-operations` | HR & Operations Assistant | `hr-operations-workflow` | HR & Operations / Logistics |

### What Openskill Agent Deliberately Does Better / Differently
- **100% Local-First & Free:** No credit meter or cloud VM lock-in — works offline via Ollama + cloud failover via Gemini/OmniRoute.
- **Draft-First Safety:** All outreach, RFQ, negotiation, and HR messages land in the editable **Duet Drafts Inbox** instead of auto-sending.
- **Real Laptop Desktop Control:** Live zero-root GNOME Wayland screen vision + mouse/drag/keyboard + self-learning app guides.
