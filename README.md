# Kpedenu AI

> *Kpedenu* (Ewe: *kpeɖeŋu* — "Helper / Support").

- **Live Website:** https://immanuelpromise18-oss.github.io/openskill-agent/
- **Mobile Web App (PWA):** https://immanuelpromise18-oss.github.io/openskill-agent/app/
- **Cross-Platform Releases (Windows / macOS / Linux / Android APK):** https://github.com/immanuelpromise18-oss/openskill-agent/releases

A free, self-hosted, offline-first cross-platform desktop AI partner (Windows, macOS, Linux) with a **Python 3.12+ agent engine**, **Electron desktop shell** (M2), **OmniRoute + automatic offline Ollama failover**, **Sentinel approval safety**, **SQLite + FTS5 memory**, **progressive-disclosure `SKILL.md` skills**, **desktop hands** (M4), **voice & creative studio** (M5), and an **Agent Factory** (M6).

## Architecture Docs
- [Locked-In Decisions](docs/DECISIONS.md)
- [Phase 0 Research Plan](docs/PHASE0_RESEARCH_PLAN.md)
- [Phase 0 Synthesis (Borrow vs. Reject)](docs/research/SYNTHESIS.md)

## Quick Start (M1 CLI Engine — Zero External Dependencies)

```bash
cd engine
PYTHONPATH=src python3 -m engine.cli
```

Run tests (100% offline):
```bash
cd engine
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
