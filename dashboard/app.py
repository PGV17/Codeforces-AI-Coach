"""
dashboard/app.py
----------------
Streamlit dashboard for the Codeforces AI Coach.
"""

import sys
import asyncio
from pathlib import Path
from typing import Any, Dict, List, Optional

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ai.fetch import fetch_all
from ai.analysis import generate_rating_analysis


# --- Configuration -------------------------------------------------------------
VERDICT_LABELS = {
    "OK": "Accepted",
    "WRONG_ANSWER": "Wrong answer",
    "TIME_LIMIT_EXCEEDED": "Time limit",
    "MEMORY_LIMIT_EXCEEDED": "Memory limit",
    "RUNTIME_ERROR": "Runtime error",
    "COMPILATION_ERROR": "Compilation error",
    "PRESENTATION_ERROR": "Presentation error",
    "IDLENESS_LIMIT_EXCEEDED": "Idleness limit",
    "SECURITY_VIOLATION": "Security violation",
    "SKIPPED": "Skipped",
    "UNKNOWN": "Unknown",
}

st.set_page_config(
    page_title="Codeforces AI Coach",
    page_icon=":material/insights:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .pattern-badge {
        background: #fff3e0;
        color: #e65100;
        padding: 0.2rem 0.5rem;
        border-radius: 0.3rem;
        font-size: 0.75rem;
        margin: 0.1rem;
        display: inline-block;
    }
    .verdict-ok { color: #2e7d32; font-weight: bold; }
    .verdict-wa { color: #c62828; font-weight: bold; }
    .verdict-tle { color: #ef6c00; font-weight: bold; }
    .verdict-mle { color: #6a1b9a; font-weight: bold; }
    .verdict-re { color: #b71c1c; font-weight: bold; }
</style>
""", unsafe_allow_html=True)


# --- Session State -------------------------------------------------------------

def init_session_state():
    """Initialize session state variables."""
    if "handle" not in st.session_state:
        st.session_state.handle = ""
    if "mode" not in st.session_state:
        st.session_state.mode = "fixture"
    if "rating_data" not in st.session_state:
        st.session_state.rating_data = None
    if "submissions" not in st.session_state:
        st.session_state.submissions = None


init_session_state()


# --- Helpers -------------------------------------------------------------------

async def load_data(handle: str, mode: str):
    """Load rating history and submissions."""
    result = await fetch_all(handle, mode)
    st.session_state.rating_data = result.rating_history
    st.session_state.submissions = result.submissions
    return result


def verdict_label(verdict: Optional[str]) -> str:
    """Return a human-readable submission result."""
    return VERDICT_LABELS.get(verdict or "", (verdict or "Unknown").replace("_", " ").title())


def format_verdict(verdict: Optional[str]) -> str:
    """Format a result with a color class."""
    classes = {
        "OK": "verdict-ok",
        "WRONG_ANSWER": "verdict-wa",
        "TIME_LIMIT_EXCEEDED": "verdict-tle",
        "MEMORY_LIMIT_EXCEEDED": "verdict-mle",
        "RUNTIME_ERROR": "verdict-re",
    }
    cls = classes.get(verdict or "", "")
    return f'<span class="{cls}">{verdict_label(verdict)}</span>'


def count_unique_solved(submissions: List[Dict[str, Any]]) -> int:
    """Count distinct accepted problems."""
    solved = set()
    for submission in submissions:
        if submission.get("verdict") != "OK":
            continue
        problem = submission.get("problem") or {}
        contest_id = problem.get("contestId")
        index = problem.get("index")
        if contest_id is not None and index:
            solved.add((int(contest_id), str(index)))
    return len(solved)


def recent_trend(ratings: List[int]) -> str:
    """Describe the most recent rating direction without technical jargon."""
    recent = ratings[-5:] if len(ratings) >= 5 else ratings
    if len(recent) < 2:
        return "Not enough data"
    change = recent[-1] - recent[0]
    if change > 25:
        return "Improving"
    if change < -25:
        return "Declining"
    return "Steady"


# --- Sidebar -------------------------------------------------------------------

with st.sidebar:
    st.title("Codeforces AI Coach")
    st.markdown("---")

    # Handle input
    handle = st.text_input(
        "Codeforces Handle",
        value=st.session_state.handle,
        placeholder="e.g., tourist, jiangly, Benq",
    ).strip().lower()

    # Data source selector
    mode_label = st.radio(
        "Data Source",
        ["Sample data", "Live Codeforces data"],
        index=0 if st.session_state.mode == "fixture" else 1,
        help="Sample data loads instantly. Live data uses the public Codeforces profile.",
    )
    mode_value = "fixture" if mode_label == "Sample data" else "live"

    # Load button
    if st.button("Load Profile", type="primary", use_container_width=True):
        if handle:
            st.session_state.handle = handle
            st.session_state.mode = mode_value
            with st.spinner(f"Loading profile for {handle}..."):
                asyncio.run(load_data(handle, mode_value))
            st.success(
                f"Profile loaded: {len(st.session_state.rating_data)} contests "
                f"and {len(st.session_state.submissions)} submissions."
            )
            st.rerun()
        else:
            st.error("Please enter a Codeforces handle.")

    st.markdown("---")

    # Quick stats
    if st.session_state.rating_data:
        ratings = [r["newRating"] for r in st.session_state.rating_data]
        st.metric("Current Rating", ratings[-1] if ratings else "N/A")
        st.metric("Peak Rating", max(ratings) if ratings else "N/A")
        st.metric("Contests", len(ratings))
        if len(ratings) >= 2:
            st.metric("Recent Form", recent_trend(ratings))

    st.markdown("---")
    st.caption("Built for AI Engineer portfolio demonstration")


# --- Main Content --------------------------------------------------------------

if not st.session_state.handle:
    st.info("Enter a Codeforces handle in the sidebar and click **Load Profile** to begin.")

    st.markdown("### What this dashboard shows")
    st.markdown("""
    **Performance Analysis**
    - Profile snapshot and recent form
    - Rating analysis with trend, volatility, and next-contest prediction
    - Rating progression and contest changes
    - Submission results and topic mastery
    """)

    st.markdown("---")
    st.markdown("### Try a sample profile")
    st.code("tourist  # Grandmaster, 3800+ rating")
    st.code("jiangly  # Legendary Grandmaster")
    st.code("Benq     # Top US competitor")

else:
    # --- Performance Analysis --------------------------------------------------
    with st.container():
        st.header("Performance Analysis")

        if not st.session_state.rating_data:
            st.info("Load a profile to see your performance analysis.")
        else:
            rating_data = st.session_state.rating_data
            submissions = st.session_state.submissions or []

            ratings = [r["newRating"] for r in rating_data]
            contests = [f"{r['contestId']}: {r['contestName'][:30]}" for r in rating_data]
            deltas = [r["newRating"] - r["oldRating"] for r in rating_data]
            dates = [pd.to_datetime(r["ratingUpdateTimeSeconds"], unit="s") for r in rating_data]

            df = pd.DataFrame({
                "contest": contests,
                "rating": ratings,
                "delta": deltas,
                "date": dates,
                "rank": [r["rank"] for r in rating_data],
            })

            # Profile Snapshot first
            st.subheader("Profile Snapshot")
            current_rating = ratings[-1] if ratings else None
            peak_rating = max(ratings) if ratings else None
            latest_rank = rating_data[-1].get("rank") if rating_data else None
            solved_count = count_unique_solved(submissions)
            trend = recent_trend(ratings)

            snap1, snap2, snap3, snap4, snap5 = st.columns(5)
            with snap1:
                st.metric("Current Rating", current_rating or "N/A")
            with snap2:
                st.metric("Peak Rating", peak_rating or "N/A")
            with snap3:
                st.metric("Latest Contest Rank", latest_rank or "N/A")
            with snap4:
                st.metric("Problems Solved", solved_count)
            with snap5:
                st.metric("Recent Trend", trend)

            st.caption(
                f"Based on {len(ratings)} rated contests and "
                f"{len(submissions)} recent submissions."
            )

            # Rating Analysis
            analysis = generate_rating_analysis(
                st.session_state.handle,
                rating_data,
                submissions,
            )
            prediction = analysis.get("predictions") or {}

            st.subheader("Rating Analysis")
            an1, an2, an3, an4 = st.columns(4)
            with an1:
                st.metric("Volatility", analysis["volatility"].title())
            with an2:
                st.metric("Avg Rating Swing", round(analysis["volatilityScore"]))
            with an3:
                st.metric(
                    "Predicted Next Rating",
                    prediction.get("predicted_rating", "N/A"),
                )
            with an4:
                st.metric(
                    "Prediction Confidence",
                    str(prediction.get("confidence", "N/A")).title(),
                )
            st.caption(
                f"Trend: {analysis['trend'].title()} | "
                f"Major drops: {len(analysis['majorDrops'])} | "
                f"Major gains: {len(analysis['majorGains'])}"
            )

            # Rating Progression & Contest Changes
            st.subheader("Rating Progression & Contest Changes")

            st.markdown("**Rating Progression**")
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df["date"],
                y=df["rating"],
                mode="lines+markers",
                name="Rating",
                line=dict(color="#1f77b4", width=2),
                marker=dict(size=8),
                hovertemplate="%{x}<br>Rating: %{y}<br>Change: %{customdata}<extra></extra>",
                customdata=df["delta"],
            ))
            fig.add_hline(
                y=peak_rating,
                line_dash="dash",
                line_color="green",
                annotation_text=f"Peak: {peak_rating}",
            )
            fig.update_layout(
                title="Rating over time",
                xaxis_title="Date",
                yaxis_title="Rating",
                height=500,
                hovermode="x unified",
            )
            st.plotly_chart(fig, use_container_width=True)

            col1, col2 = st.columns(2)

            with col1:
                st.markdown("**Contest Rating Changes**")
                colors = ["green" if d > 0 else "red" if d < 0 else "gray" for d in deltas]
                fig_delta = go.Figure()
                fig_delta.add_trace(go.Bar(
                    x=df["contest"],
                    y=df["delta"],
                    marker_color=colors,
                    name="Rating change",
                ))
                fig_delta.update_layout(
                    title="Rating change by contest",
                    xaxis_title="Contest",
                    yaxis_title="Rating change",
                    height=400,
                )
                st.plotly_chart(fig_delta, use_container_width=True)

            with col2:
                st.markdown("**Recent Form and Stability**")
                window = min(5, len(ratings))
                rolling_mean = pd.Series(ratings).rolling(window).mean()
                rolling_std = pd.Series(ratings).rolling(window).std()

                fig_rolling = go.Figure()
                fig_rolling.add_trace(go.Scatter(
                    x=df["date"],
                    y=rolling_mean,
                    name=f"{window}-contest average",
                    line=dict(color="blue"),
                ))
                fig_rolling.add_trace(go.Scatter(
                    x=df["date"],
                    y=rolling_std,
                    name=f"{window}-contest swing",
                    line=dict(color="orange"),
                    yaxis="y2",
                ))
                fig_rolling.update_layout(
                    title="Recent form and stability",
                    xaxis_title="Date",
                    yaxis_title="Rating",
                    yaxis2=dict(title="Swing", overlaying="y", side="right"),
                    height=400,
                )
                st.plotly_chart(fig_rolling, use_container_width=True)

            st.markdown("**Contest History**")
            display_df = df.copy()
            display_df["date"] = display_df["date"].dt.strftime("%Y-%m-%d")
            display_df["delta"] = display_df["delta"].apply(lambda x: f"{x:+d}")
            st.dataframe(
                display_df[["date", "contest", "rating", "delta", "rank"]],
                use_container_width=True,
                hide_index=True,
            )

            major_changes = df[abs(df["delta"]) >= 50].copy()
            if not major_changes.empty:
                st.markdown("**Biggest Rating Swings (50+ points)**")
                major_changes["delta"] = major_changes["delta"].apply(lambda x: f"{x:+d}")
                st.dataframe(
                    major_changes[["date", "contest", "rating", "delta", "rank"]],
                    use_container_width=True,
                    hide_index=True,
                )

            # Submission Outcomes & Topic Mastery
            st.subheader("Submission Outcomes & Topic Mastery")

            if submissions:
                verdicts = [s.get("verdict", "UNKNOWN") for s in submissions if s.get("verdict")]
                verdict_counts = pd.Series(verdicts).value_counts()
                verdict_names = [verdict_label(v) for v in verdict_counts.index]

                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("**Submission Results**")
                    fig_verdict = px.pie(
                        values=verdict_counts.values,
                        names=verdict_names,
                        title="Accepted vs. failed attempts",
                    )
                    st.plotly_chart(fig_verdict, use_container_width=True)

                with col2:
                    st.markdown("**Result Breakdown**")
                    for verdict, count in verdict_counts.items():
                        st.markdown(
                            f"{format_verdict(verdict)}: **{count}**",
                            unsafe_allow_html=True,
                        )

                all_tags = []
                tag_verdicts = {}
                tag_ratings = {}

                for submission in submissions:
                    problem = submission.get("problem", {})
                    tags = problem.get("tags", [])
                    rating = problem.get("rating")
                    verdict = submission.get("verdict")

                    for tag in tags:
                        all_tags.append(tag)
                        if verdict:
                            tag_verdicts.setdefault(tag, {})
                            tag_verdicts[tag][verdict] = tag_verdicts[tag].get(verdict, 0) + 1
                        if rating:
                            tag_ratings.setdefault(tag, []).append(rating)

                tag_counts = pd.Series(all_tags).value_counts().head(20)

                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("**Practice Volume by Topic**")
                    fig_tags = px.bar(
                        x=tag_counts.values,
                        y=tag_counts.index,
                        orientation="h",
                        title="Problems attempted by topic",
                    )
                    fig_tags.update_layout(yaxis=dict(autorange="reversed"))
                    st.plotly_chart(fig_tags, use_container_width=True)

                with col2:
                    st.markdown("**Topics to Strengthen**")
                    tag_stats = []
                    for tag, counts in tag_verdicts.items():
                        total = sum(counts.values())
                        wrong = counts.get("WRONG_ANSWER", 0)
                        time_limit = counts.get("TIME_LIMIT_EXCEEDED", 0)
                        memory = counts.get("MEMORY_LIMIT_EXCEEDED", 0)
                        accepted = counts.get("OK", 0)
                        tag_stats.append({
                            "tag": tag,
                            "total": total,
                            "wrong_rate": wrong / total if total > 0 else 0,
                            "time_limit_rate": time_limit / total if total > 0 else 0,
                            "memory_rate": memory / total if total > 0 else 0,
                            "accepted_rate": accepted / total if total > 0 else 0,
                            "avg_rating": np.mean(tag_ratings.get(tag, [0])),
                        })

                    tag_df = pd.DataFrame(tag_stats).sort_values("wrong_rate", ascending=False).head(15)
                    fig_wa = px.bar(
                        tag_df,
                        x="wrong_rate",
                        y="tag",
                        orientation="h",
                        color="avg_rating",
                        color_continuous_scale="RdYlGn_r",
                        title="Wrong-answer rate by topic",
                        hover_data=["total", "accepted_rate", "time_limit_rate", "memory_rate"],
                    )
                    fig_wa.update_layout(yaxis=dict(autorange="reversed"))
                    st.plotly_chart(fig_wa, use_container_width=True)

                st.markdown("**Patterns to Watch**")
                failed = [
                    submission for submission in submissions
                    if submission.get("verdict") not in (None, "OK")
                ]
                if failed:
                    failed_counts = pd.Series(
                        [s.get("verdict") for s in failed]
                    ).value_counts()
                    wrong = failed_counts.get("WRONG_ANSWER", 0)
                    time_limit = failed_counts.get("TIME_LIMIT_EXCEEDED", 0)
                    runtime = failed_counts.get("RUNTIME_ERROR", 0)

                    if wrong:
                        st.markdown(
                            f"- **Wrong answers ({wrong})**: check small inputs, duplicate values, "
                            "and maximum constraints before submitting."
                        )
                    if time_limit:
                        st.markdown(
                            f"- **Time-limit misses ({time_limit})**: estimate complexity first "
                            "and optimize input/output when the limit is tight."
                        )
                    if runtime:
                        st.markdown(
                            f"- **Runtime errors ({runtime})**: review array bounds, empty input, "
                            "and initialization before coding."
                        )
                else:
                    st.success("No failed submissions in the recent window.")

                with st.expander("Languages Used", expanded=False):
                    langs = [s.get("programmingLanguage", "Unknown") for s in submissions]
                    lang_counts = pd.Series(langs).value_counts()
                    fig_lang = px.pie(values=lang_counts.values, names=lang_counts.index)
                    st.plotly_chart(fig_lang, use_container_width=True)
            else:
                st.info("Load a profile with recent submissions to see outcome and topic analysis.")

# --- Footer --------------------------------------------------------------------

st.markdown("---")
st.caption("Codeforces AI Coach | Built for AI Engineer Portfolio")
