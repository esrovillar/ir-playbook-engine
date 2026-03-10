# CLAUDE.md — IR Playbook Engine

## About
Automated IR playbook framework. YAML playbooks define procedures, Python engine orchestrates execution.

## Architecture
- `src/models/` — Dataclasses: Playbook, Incident, Evidence, Timeline
- `src/engine/` — Core: PlaybookLoader, Orchestrator, ActionRunner, DecisionEngine, Severity
- `src/storage/` — SQLite DB + file-based evidence store
- `src/notifications/` — Telegram/Slack alerting
- `src/reporting/` — Timeline, executive, and technical report generators
- `src/cli/` — Click CLI + Rich dashboard
- `playbooks/` — 6 YAML playbooks (ransomware, BEC, data exfil, phishing, cred theft, insider threat)

## Running
```bash
python -m src.cli.main playbooks list
python -m src.cli.main incident start --playbook ransomware --severity critical --operator "Esteban"
python -m src.cli.main incident run --id INC-2026-0001 --interactive
```

## Frameworks
- NIST 800-61 (ransomware, data exfil, credential theft)
- SANS PICERL (BEC, phishing)
- ISO 27035 (insider threat)

## Adding Playbooks
New YAML in playbooks/ with: name, id, version, severity, framework, author, triggers, variables, phases (each with steps). Actions: prompt, investigate, contain, eradicate, recover, notify, collect, document.
