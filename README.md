# 📊 IR-Playbook-Engine

Automated Incident Response playbook framework. Define IR procedures as YAML playbooks, execute investigation and containment steps automatically, and coordinate team response with real-time notifications.

## Features

- **YAML Playbooks** — Define IR procedures as code (version-controlled, auditable)
- **Pre-built Playbooks** — Ransomware, BEC, Data Exfil, Phishing, Credential Theft, Insider Threat
- **Automated Actions** — Execute containment, investigation, and recovery steps
- **Evidence Collection** — Automated artifact gathering (logs, memory, network captures)
- **Decision Trees** — Conditional logic based on findings at each step
- **Severity Scoring** — Dynamic severity calculation based on evidence
- **Team Coordination** — Telegram/Slack notifications, task assignment, status tracking
- **Timeline Generation** — Automatic incident timeline from executed steps
- **Compliance Ready** — NIST 800-61, SANS PICERL, ISO 27035 aligned
- **Audit Trail** — Every action logged with timestamps and operator info

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  YAML Playbooks │────▶│  Playbook Engine  │────▶│  Action Runner  │
│  (IR procedures)│     │  (orchestrator)   │     │  (exec steps)   │
└─────────────────┘     └────────┬─────────┘     └────────┬────────┘
                                 │                         │
                        ┌────────▼─────────┐     ┌────────▼────────┐
                        │  Decision Engine │     │  Evidence Store │
                        │  (conditional    │     │  (artifacts,    │
                        │   logic)         │     │   logs, files)  │
                        └────────┬─────────┘     └────────┬────────┘
                                 │                         │
                        ┌────────▼─────────┐     ┌────────▼────────┐
                        │  Notifier        │     │  Report Gen     │
                        │  (Telegram/Slack)│     │  (timeline,     │
                        └──────────────────┘     │   executive)    │
                                                 └─────────────────┘
```

## Playbook Structure

```yaml
# playbooks/ransomware.yaml
name: Ransomware Incident Response
id: PB-RANSOM-001
version: "1.0"
severity: critical
framework: NIST-800-61
author: Esteban Rojas Villar

triggers:
  - ransomware_detected
  - encryption_activity
  - ransom_note_found

variables:
  affected_host: ""
  affected_user: ""
  malware_family: ""
  encryption_scope: ""

phases:
  - id: identification
    name: Identification
    steps:
      - id: confirm_ransomware
        action: prompt
        message: "Confirm ransomware indicators on {{affected_host}}"
        options: [confirmed, false_positive]
        on_confirmed: contain_network
        on_false_positive: close_fp

      - id: identify_variant
        action: investigate
        command: "Check ransom note and encrypted file extensions"
        collect:
          - ransom_note
          - encrypted_sample
          - process_list

  - id: containment
    name: Containment
    steps:
      - id: contain_network
        action: contain
        type: network_isolate
        target: "{{affected_host}}"
        notify: [soc_team, ir_lead, management]
        severity_bump: +1

      - id: disable_account
        action: contain
        type: disable_account
        target: "{{affected_user}}"
```

## Quick Start

```bash
# Clone
git clone https://github.com/esrovillar/ir-playbook-engine.git
cd ir-playbook-engine

# Install
pip install -r requirements.txt

# List available playbooks
python -m src.cli.main playbooks list

# Start an incident with a playbook
python -m src.cli.main incident start --playbook ransomware --severity critical

# Check incident status
python -m src.cli.main incident status --id INC-2026-0001

# Generate incident report
python -m src.cli.main report generate --id INC-2026-0001 --format markdown

# Interactive mode (guided step-by-step)
python -m src.cli.main incident run --playbook ransomware --interactive
```

## Pre-built Playbooks

| Playbook | ID | Phases | Steps | Framework |
|----------|----|--------|-------|-----------|
| Ransomware | PB-RANSOM-001 | 6 | 24 | NIST 800-61 |
| Business Email Compromise | PB-BEC-001 | 5 | 18 | SANS PICERL |
| Data Exfiltration | PB-EXFIL-001 | 5 | 20 | NIST 800-61 |
| Phishing | PB-PHISH-001 | 4 | 15 | SANS PICERL |
| Credential Theft | PB-CRED-001 | 5 | 19 | NIST 800-61 |
| Insider Threat | PB-INSIDER-001 | 5 | 21 | ISO 27035 |

## Project Structure

```
ir-playbook-engine/
├── src/
│   ├── engine/
│   │   ├── playbook_loader.py    # YAML playbook parser & validator
│   │   ├── orchestrator.py       # Main execution engine
│   │   ├── action_runner.py      # Step execution & automation
│   │   ├── decision_engine.py    # Conditional logic processor
│   │   └── severity.py           # Dynamic severity scoring
│   ├── models/
│   │   ├── incident.py           # Incident data model
│   │   ├── playbook.py           # Playbook data model
│   │   ├── evidence.py           # Evidence & artifact model
│   │   └── timeline.py           # Timeline event model
│   ├── storage/
│   │   ├── database.py           # SQLite incident store
│   │   └── evidence_store.py     # File-based evidence storage
│   ├── notifications/
│   │   ├── telegram.py           # Telegram notifications
│   │   └── slack.py              # Slack notifications
│   ├── reporting/
│   │   ├── timeline_gen.py       # Incident timeline generator
│   │   ├── executive_report.py   # Executive summary generator
│   │   └── technical_report.py   # Detailed technical report
│   └── cli/
│       ├── main.py               # CLI entry point
│       └── dashboard.py          # Rich incident dashboard
├── playbooks/
│   ├── ransomware.yaml
│   ├── bec.yaml
│   ├── data_exfil.yaml
│   ├── phishing.yaml
│   ├── credential_theft.yaml
│   └── insider_threat.yaml
├── config/
│   └── config.yaml
├── evidence/                     # Collected artifacts
├── reports/                      # Generated reports
├── tests/
├── requirements.txt
└── README.md
```

## Incident Lifecycle

```
New → Identified → Contained → Eradicated → Recovered → Closed
                                                          │
                                                    Lessons Learned
```

## Configuration

```yaml
# config/config.yaml
engine:
  playbook_dir: "playbooks/"
  evidence_dir: "evidence/"
  reports_dir: "reports/"
  auto_severity: true

notifications:
  telegram:
    enabled: true
    bot_token: "YOUR_BOT_TOKEN"
    chat_id: "YOUR_CHAT_ID"

database:
  path: "incidents.db"

compliance:
  framework: "NIST-800-61"  # NIST-800-61, SANS-PICERL, ISO-27035
  require_approval: true     # Require approval for containment actions
  max_response_time: 60      # Minutes before escalation
```

## Requirements

- Python 3.9+
- PyYAML, Jinja2
- Rich (CLI dashboard)
- Click (CLI framework)
- SQLite3

## Author

**Esteban Rojas Villar** — Senior Cybersecurity Incident Responder
- LinkedIn: [linkedin.com/in/estebanrojas](https://linkedin.com/in/estebanrojas)
- BSides San José (Costa Rica) Founder & Organizer

## License

MIT
