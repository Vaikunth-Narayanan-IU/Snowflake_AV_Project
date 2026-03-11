# CollabTech AI - AV Ops Incident Assistant

CollabTech AI is a production-ready Streamlit prototype for enterprise Collaboration Technology / AV Operations teams. It simulates a real internal incident assistant used to triage conference room failures, identify likely causes, guide troubleshooting, and generate ticket-ready summaries for Jira or ServiceNow.

This project is tailored to enterprise environments like Snowflake, where room uptime and executive meeting readiness directly affect productivity and stakeholder confidence.

## Why This Is Relevant for Snowflake Collaboration Technology
- Supports fast first-response triage across distributed offices and room types.
- Standardizes troubleshooting workflows for AV technicians, collaboration engineers, and network teams.
- Surfaces business impact and escalation ownership for executive/high-criticality incidents.
- Demonstrates how AI-ready architecture can layer onto existing AV operations without external dependencies.

## Key Features
- Enterprise operations dashboard with:
  - total rooms/devices
  - room health mix
  - open incident category counts
  - issue frequency and incident trends
- Incident submission workflow with AV-specific fields and validation.
- Rule-based diagnostic engine returning:
  - top 3 probable causes
  - severity + confidence
  - ordered troubleshooting steps
  - recommended owner + escalation path
  - estimated business impact
- AI summary panel with exportable ticket note (`.txt`).
- Incident history with filters by location, severity, device, platform, and status.
- Room/device health inventory and meeting readiness scores.
- Event readiness checker for high-visibility meetings.
- LLM-ready prompt templates for future OpenAI/Anthropic integration.

## Architecture
```text
Snowflake_AV_Project/
  .streamlit/
    config.toml
  data/
    rooms.json
    devices.json
    incidents.json
  src/
    __init__.py
    app.py
    diagnostics.py
    rules.py
    utils.py
    prompts.py
    mock_data.py
  .gitignore
  render.yaml
  requirements.txt
  start.sh
  README.md
```

## Data Profile (Mock, Deterministic)
- 29 offices
- 117 rooms
- 612 AV devices
- 56 incidents

Included fields: room capacity, installed platforms, firmware status, network status, vendor, maintenance dates, and meeting readiness score.

## Local Setup
### 1. Create and activate virtual environment
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run locally
```bash
streamlit run src/app.py
```

Or run with Render-style startup command:
```bash
bash start.sh
```

## Render Deployment (Exact Settings)
This repo includes a `render.yaml` blueprint and `start.sh` startup script.

- Root directory: `.`
- Environment: `Python`
- Build command: `pip install -r requirements.txt`
- Start command: `bash start.sh`

`start.sh` runs Streamlit with Render-compatible host/port binding:
```bash
streamlit run src/app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
```

### Option A: Blueprint deploy (recommended)
1. In Render, choose **New +** -> **Blueprint**.
2. Connect this GitHub repository.
3. Render reads `render.yaml` and provisions the web service automatically.

### Option B: Manual web service setup
1. Create a **Web Service** from this repository.
2. Set the commands exactly as above.
3. Deploy.

## Runtime Behavior and Reliability Notes
- No external APIs are required; app runs entirely on local/mock JSON.
- If `data/*.json` files are missing, deterministic mock data is regenerated automatically.
- Path handling is based on `pathlib` and `__file__`, so local and deployed paths remain stable.

## Future Enhancements
- OpenAI/Anthropic diagnostics reasoning and confidence calibration.
- ServiceNow/Jira API ticket creation.
- Zoom/Teams/Meet telemetry ingestion.
- Predictive incident detection and SLA breach forecasting.
- Real-time incident timelines and alert routing.
- Role-based access control and audit logging.
