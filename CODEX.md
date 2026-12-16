# CODEX.md — Codex entry point for FORGE

Start with `CLAUDE.md` for the project overview, layout, commands, and boundaries.
This file intentionally points back to `CLAUDE.md` so both agents self-orient on
first contact.

Project: FORGE — Automated Linux Operations Lab (repo `forge-ops`).
Key facts: releases `1.1.0` (good) and `2.0.0` (deliberately faulty health);
Ansible playbooks are the single automation path; Rundeck jobs call the same
`scripts/run-job.sh`; tests live in `tests/`; docs are in `docs/`.
