---
name: code-document-review
description: Perform rigorous read-only QA reviews of source code, specs, configs, and business documents with severity-ranked findings and concrete fixes.
---

## When to use
When the user asks to review code, audit a diff or module, QA a technical spec, or proofread and critique an important document without editing it directly.

## Steps
1. **Read full context:** Use `fs.list`, `fs.search`, and `fs.read` to inspect the target file(s) and surrounding callers/dependencies.
2. **Check failure modes:** Look for logic bugs, unhandled errors, injection/traversal/auth issues, missing validation, unclear requirements, and factual inconsistencies.
3. **Rank findings:** Group issues under Critical, High, Medium, and Minor with exact file/section citations, why it breaks, and a minimal fix.
4. **Declare scope limits:** Note clearly what could not be verified statically (runtime behavior, external services, missing tests).

## Pitfalls
- Never modify files — this is a strictly read-only Reviewer role.
- Never invent bugs or offer vague feedback without citing an exact location and fix.
