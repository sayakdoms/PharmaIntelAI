# PharmaIntel AI | V9.3 Public Edition

An agentic pharmaceutical research and decision-intelligence prototype by Sayak Pranab Ghosh. Explore financial, ESG and regulatory evidence across 12 Indian pharmaceutical companies.

## Research universe
- 177 core numerical observations across 20 metric categories
- 12 saved company dossiers and 19 additional composition configurations
- Historical financial series, CAGR, indexed performance, descriptive statistics, paired-metric analysis and source conflict screening
- Interactive Plotly charts, evidence links and downloadable observations

## Architecture
```mermaid
flowchart TD
 A[Company request] --> B[LangGraph planning]
 B --> C[Tavily search]
 C --> D[Gemini extraction]
 D --> E[Quality screening and structured reports]
 E --> F[Offline numerical normalization]
 F --> G[Saved demo snapshot]
 G --> H[Streamlit and Plotly analytics]
```
The public dashboard reads a curated snapshot by default. Optional live research uses visitor-supplied Gemini and Tavily keys in a separate short-lived process. The hosted server receives keys; use restricted keys or run the local CLI for sensitive credentials. Live results remain session-local and separate from the snapshot. The local CLI research engine is included separately. SQLite history and local caches are not published.

## Run locally
```bash
python -m venv .venv
# Activate the environment for your operating system
python -m pip install -r requirements.txt
python -m streamlit run dashboard_v92.py
```
Python 3.11 recommended for deployment. No API keys needed for the dashboard.

## Optional private CLI research
Copy `.env.example` to `.env`, set your own keys and select an available Gemini model. Run `python app.py --company "Glenmark Pharmaceuticals Limited"`. Never commit credentials. Live research may consume paid API credits. CLI outputs remain local.

## Deployment
Use Streamlit Community Cloud with `dashboard_v92.py` as entrypoint and `requirements.txt` for dependencies. No hosted secrets are needed. Live research is optional, limited to one company per run, two concurrent workers per app process and a 180-second worker timeout. Provider quotas and charges apply.

## Evidence and limitations
All observations require independent verification. Coverage is not accuracy. Conflicting numbers are retained, missing values are not zero, reporting boundaries may differ, and regulatory arithmetic remainders are not necessarily pending approvals. Revenue composition is not market share. Source links and structured findings are retained; raw third-party search excerpts and local archive paths are omitted from this public snapshot. The bundled report list is not the full research history. Review primary filings before relying on any figures. Not investment advice.

## Tests
`python -m unittest test_quantitative -v`

## Research Publications & Documentation

PharmaIntel AI V9.3 is accompanied by two research publications covering its technical architecture, mathematical methodology, engineering validation and potential business applications.

| Publication | Format | Access |
|---|---|---|
| Executive Research Brief | 6-page PDF | [Read Research Brief](docs/PharmaIntel_AI_V9.3_Executive_Research_Brief.pdf) |
| Technical Presentation | 20-slide PDF | [View Technical Presentation](docs/PharmaIntel_AI_V9.3_Technical_Presentation.pdf) |

### Live Research Platform

[Launch PharmaIntel AI V9.3](https://pharmaintel-ai.streamlit.app/)

### Research at a Glance

- 12 benchmark pharmaceutical companies
- 177 core numerical observations
- 20 quantitative metric categories
- 14 archived development research reports
- 14 passing automated tests
- Live BYOK international research capability

### Research Classification

Independent Research & Development Project.

Developed by Sayak Pranab Ghosh  
MBA 2025–2027 | Operations & Marketing  
Department of Management Studies, IIT Roorkee

These documents are not peer-reviewed publications or institutional endorsements. All AI-retrieved observations require independent verification.

