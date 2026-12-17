---
title: Codeforces Coach
emoji: 📈
colorFrom: blue
colorTo: black
sdk: docker
app_port: 7860
pinned: false
---

# Codeforces Coach

A Codeforces analytics dashboard. Enter a handle to see:

- **Profile snapshot** — current rating, peak, rank, problems solved, recent trend
- **Rating analysis** — volatility, average swing, predicted next rating, confidence
- **Rating progression** — rating over time, per-contest changes, rolling form
- **Submission outcomes** — accepted vs failed attempts, verdict breakdown
- **Topic mastery** — practice volume by tag, wrong-answer rates, weak topics

## Quick Start

1. Enter a Codeforces handle (e.g., `tourist`, `jiangly`, `Benq`)
2. Click **Load profile** — uses bundled fixture data for instant results
3. Explore the performance analysis sections

## Configuration

Set these as **Space secrets** in the HF Spaces settings:

| Variable | Default | Description |
|----------|---------|-------------|
| `INGEST_MODE` | `fixture` | `fixture` (offline) or `live` (Codeforces API) |
| `MAX_SUBMISSIONS` | `500` | Maximum submissions fetched per user |

## Local Development

```bash
# Build
docker build -f Dockerfile.hf -t codeforces-coach .

# Run
docker run -p 7860:7860 codeforces-coach
```

Then open http://localhost:7860

## Architecture

- **Dashboard**: Streamlit + Plotly
- **Analysis**: Direct rating and submission analytics from Codeforces data
- **Data Source**: Public Codeforces API (rating history, submissions, problem metadata)
- **Prediction**: TensorFlow/Keras when installed, linear fallback otherwise

## License

MIT
