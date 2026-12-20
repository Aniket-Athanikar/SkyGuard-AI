# SkyGuard AI

**Agentic AI Drone Security Analyst** — a prototype for monitoring a property, analysing simulated drone observations, tracking objects, and raising security alerts.

SkyGuard AI demonstrates how an AI-assisted security workflow can turn drone telemetry and frame descriptions into searchable security events and actionable alerts.

> **Prototype scope:** Video is simulated with text-based frame descriptions and telemetry, as permitted by the assignment. This project does not currently require live CCTV or real-time video ingestion.

##  Live Demo

**[Open SkyGuard AI — Live Application](https://aniket-athanikar-skyguard-ai-app-lgmcom.streamlit.app/)**

The application is deployed on Streamlit Community Cloud.

## Features

- **Simulated drone monitoring:** Process demo telemetry and text descriptions of individual video frames.
- **AI-assisted frame analysis:** Extract objects and events from frame descriptions.
- **Object tracking and context:** Maintain object identity and activity history across observations.
- **Rule-based alerting:** Evaluate observations and context to identify suspicious activity, including time-sensitive activity.
- **Alert management:** Review alerts and move them through supported statuses: Active, Acknowledged, and Resolved.
- **Frame explorer:** Search indexed frames using available filters such as object, time, and zone.
- **Object tracking:** Review tracked objects and their associated activity.
- **Historical event search:** Search previously recorded security events.
- **Session summary and follow-up questions:** Generate a summary of a monitoring session and ask questions about its observations.
- **MySQL persistence:** Store frames, tracked objects, object-to-frame relationships, alerts, and session summaries.

## Architecture

```text
                 Demo Scenario
              (Telemetry + Frames)
                       |
                       v
                Simulation Layer
                 simulator.py
                       |
                       v
              AI Frame Analysis
                  analyzer.py
                       |
                       v
             Context / Object Tracking
                context_engine.py
                       |
                       v
                 Rules Engine
                   rules.py
                       |
                       v
                Agent Workflow
                   agent.py
                       |
             +---------+---------+
             |                   |
             v                   v
       MySQL Database        Security Alerts
       frames                Active
       tracked_objects       Acknowledged
       frame_objects         Resolved
       alerts
       session_summaries
             |
             v
       Streamlit Dashboard
       Overview
       Live Monitoring
       Frame Explorer
       Object Tracking
       Alerts Center
```

### Main processing flow

1. The simulator loads a demo scenario containing telemetry and text descriptions of frames.
2. The analysis component interprets each frame description and extracts relevant observations.
3. The context engine tracks observed objects and maintains context across frames.
4. The rules engine evaluates observations and context against security rules.
5. The agent workflow coordinates the processing stages.
6. The database stores frame-level observations, object relationships, and alerts.
7. The Streamlit dashboard presents monitoring results and supports investigation.

## Technology stack

| Area | Technology |
|---|---|
| Language | Python |
| Dashboard | Streamlit |
| Database | MySQL |
| Agent workflow | LangGraph |
| AI analysis | NVIDIA NIM |
| Data validation / models | Pydantic |
| Testing | Pytest |

## Project structure

```text
SkyGuardAI/
├── app.py
├── components/
│   ├── badges.py
│   ├── cards.py
│   ├── dropdowns.py
│   ├── html_helpers.py
│   ├── page_header.py
│   ├── sidebar.py
│   └── tables.py
├── data/
│   └── demo_scenario.json
├── pages/
│   ├── alerts_center.py
│   ├── frame_explorer.py
│   ├── live_monitoring.py
│   ├── object_tracking.py
│   └── overview.py
├── skyguard/
│   ├── agent.py
│   ├── analyzer.py
│   ├── context_engine.py
│   ├── database.py
│   ├── historical_search.py
│   ├── rules.py
│   ├── session_questions.py
│   ├── session_summary.py
│   └── simulator.py
├── styles/
│   └── theme.py
└── tests/
```

The tree above highlights the main application modules. Additional configuration, model, and test files may also be present.

## Run locally

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd SkyGuardAI
```

### 2. Create and activate a virtual environment

**Windows Command Prompt:**

```cmd
py -3.11 -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

If the repository contains `requirements.txt`:

```bash
pip install -r requirements.txt
```

### 4. Configure services and credentials

Configure the MySQL connection and NVIDIA NIM credentials using the environment-variable names expected by the application's configuration and database code.

Do not commit API keys, database passwords, or other secrets to GitHub. For hosted deployment, add the required values through the hosting platform's secrets manager.

### 5. Start the application

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, usually:

```text
http://localhost:8501
```

The application requires a reachable MySQL database for persisted monitoring data and database-backed dashboard features.

## Database and indexing

SkyGuard AI uses MySQL to persist the monitoring data.

Core data includes:

- **Frames:** Session, frame identifier, timestamp, zone, and analysis context.
- **Tracked objects:** Objects identified during monitoring.
- **Frame-object relationships:** Links between observed objects and the frames in which they appear.
- **Alerts:** Alert details, severity, status, and associated context.
- **Session summaries:** Stored summaries for monitoring sessions.

The frame index supports investigation using available search criteria, including time, object, and zone.

## Example scenario

A demo scenario can contain observations such as:

| Time | Zone | Simulated frame description |
|---|---|---|
| 23:58 | Main Gate | A blue truck approaches the gate. |
| 23:59 | Main Gate | The blue truck is parked near the gate. |
| 00:01 | Main Gate | A person is standing beside the parked truck. |

The agent analyses the descriptions, maintains object context, evaluates configured rules, and records relevant events and alerts. The example is illustrative; actual results depend on the configured demo scenario and rules.

## Run tests

With the project virtual environment activated, run:

```bash
pytest -q
```

Tests should use the configured test database rather than the production database. Keep test and production database credentials separate.

## Deployment

The Streamlit application can be deployed using [Streamlit Community Cloud](https://share.streamlit.io/) by connecting the GitHub repository and selecting `app.py` as the application entry point.

A separately hosted, externally reachable MySQL database is required. Configure database connection details and AI credentials using Streamlit's secrets settings. Do not place secrets in source control.

After deployment, verify that the public application can load, connect to the database, run the demo workflow, and display persisted frames and alerts.

## Project status

This is an assignment prototype demonstrating an agentic workflow for simulated drone security monitoring. It focuses on frame analysis, object context, rule-based alerting, database indexing, and an interactive investigation dashboard.

## Security note

Never commit `.env` files, API keys, database passwords, or production credentials. Use environment variables or the deployment platform's secrets manager.
