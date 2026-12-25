---
name: security-audit
description: Perform defensive security reviews, threat modeling, secret-leak scans, dependency audits, and hardening checklists for apps and infrastructure.
---

## When to use
When reviewing code, Electron/web apps, servers, APIs, or configurations for security risks.

## Steps
1. **Asset & Trust Boundary Map:** Identify credentials, user data, network boundaries, and privileged execution paths.
2. **Secret & Config Scan:** Check `.gitignore`, `.env`, logs, and repos for accidentally exposed tokens or keys.
3. **Application Hardening:** Verify input validation, least-privilege permissions, Electron `contextIsolation`/`sandbox`/fuses, and safe shell execution.
4. **Prioritized Findings:** Report findings by severity (`Critical` / `High` / `Medium` / `Low`) with exact file/line references and concrete fixes.

## Pitfalls
- Stay strictly within authorized, defensive security scope; never bypass access controls or test unauthorized targets.
