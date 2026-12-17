# Codeforces AI Coach

A Streamlit analytics dashboard for Codeforces profiles. It turns rating history, submission verdicts, problem tags, and problem metadata into clear performance insights, weakness detection, and a rating prediction. Data comes from the public Codeforces API or bundled offline fixtures.

## Live Demo

**[https://codeforces.streamlit.app/](https://codeforces.streamlit.app/)** — try the dashboard instantly (uses bundled `tourist` fixture data by default).

## What It Does

- Loads a Codeforces profile from the live public API or deterministic offline fixtures.
- Shows a profile snapshot: current rating, peak rating, latest contest rank, problems solved, and recent trend.
- Analyzes rating trajectories: trend, volatility, major drops/gains, and next-contest rating prediction.
- Plots rating progression, per-contest changes, rolling average, and recent form.
- Analyzes submission outcomes: verdict breakdown, failed-attempt patterns, and topic-level wrong-answer rates.
- Highlights weak topics based on failed submissions and average problem ratings.
- Falls back to the live Codeforces API when a handle has no bundled fixture.

## Architecture

```mermaid
flowchart LR
    CF_API["Codeforces API"] --> FETCH["ai/fetch.py"]
    FIXTURES["Offline Fixtures\n(JSONL)"] --> FETCH
    FETCH --> ANALYSIS["ai/analysis/\nRating analysis and weak tags"]
    FETCH --> DASH["dashboard/app.py\nStreamlit UI"]
    ANALYSIS --> DASH
    PREDICT["ai/predict.py\nTensorFlow or linear fallback"] --> ANALYSIS
```

## Dashboard

Enter a Codeforces handle in the sidebar, choose **Sample data** or **Live Codeforces data**, and select **Load Profile**.

The dashboard shows:

1. **Profile Snapshot** — current rating, peak rating, latest rank, solved count, recent trend.
2. **Rating Analysis** — volatility, average rating swing, predicted next rating, prediction confidence, trend, and major rating swings.
3. **Rating Progression & Contest Changes** — rating chart, per-contest deltas, rolling form/stability, full contest history.
4. **Submission Outcomes & Topic Mastery** — verdict distribution, practice volume by topic, wrong-answer rate by topic, failure patterns, and languages used.

## Quick Start

### Local Development

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run dashboard/app.py --server.port 8501
```

Open http://localhost:8501.

`requirements-dashboard.txt` contains the runtime dashboard dependencies. `requirements.txt` also includes TensorFlow and testing tools for local development.

### Docker

```bash
docker compose up --build -d
```

Open http://localhost:8501.

### Hugging Face Spaces / Streamlit Cloud

Use `Dockerfile.hf` on Hugging Face Spaces or deploy `dashboard/app.py` directly on Streamlit Community Cloud with `requirements-dashboard.txt`.

## Configuration

See `.env.example` for the template.

| Variable | Default | Description |
|----------|---------|-------------|
| `INGEST_MODE` | `fixture` | `fixture` (bundled sample data) or `live` (Codeforces API) |
| `MAX_SUBMISSIONS` | `500` | Maximum submissions fetched per user |
| `STREAMLIT_SERVER_PORT` | `8501` | Streamlit server port |

## Rating Prediction

`ai/predict.py` predicts the next contest rating from a user's rating history:

- Uses a small TensorFlow/Keras model when TensorFlow is installed.
- Falls back to linear extrapolation with NumPy when TensorFlow is unavailable.
- Clamps predictions to the valid Codeforces rating range.

## Project Structure

```
Codeforces-AI-Coach/
├── docker-compose.yml          # Dashboard container stack
├── Dockerfile.dashboard        # Streamlit dashboard image
├── Dockerfile.hf               # Hugging Face Spaces image
├── .env.example                # Configuration template
├── requirements.txt            # Full local development dependencies
├── requirements-core.txt       # Shared fetch/analysis dependencies
├── requirements-dashboard.txt  # Dashboard image dependencies
├── ai/
│   ├── fetch.py                # Codeforces API and fixture loading
│   ├── predict.py              # Rating predictor with linear fallback
│   ├── analysis/
│   │   └── analyze.py          # Rating trajectory and weak-tag analysis
│   └── fixtures/               # Offline sample data
└── dashboard/
    ├── app.py                  # Streamlit application
    └── __init__.py
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python |
| Dashboard | Streamlit and Plotly |
| Data | Public Codeforces API and JSONL fixtures |
| Analytics | Pandas and NumPy |
| Prediction | TensorFlow/Keras when installed, linear fallback otherwise |
| Containerization | Docker and Docker Compose |
