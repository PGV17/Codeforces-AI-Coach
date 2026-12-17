"""
ai/analysis/analyze.py
----------------------
Rating trajectory analysis derived directly from Codeforces data.
"""

from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from ..fetch import sort_rating_history


class TrendDirection(str, Enum):
    IMPROVING = "improving"
    DECLINING = "declining"
    STABLE = "stable"
    VOLATILE = "volatile"
    UNKNOWN = "unknown"


def _problem_key(problem: Dict[str, Any]) -> Optional[Tuple[int, str]]:
    """Return a stable (contestId, index) key for a Codeforces problem."""
    contest_id = problem.get("contestId")
    index = problem.get("index")
    if contest_id is None or not index:
        return None
    return (int(contest_id), str(index))


def build_weak_tags(submissions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Aggregate problem tags from failed submissions, strongest weaknesses first."""
    stats: Dict[str, Dict[str, Any]] = {}

    for submission in submissions:
        problem = submission.get("problem") or {}
        key = _problem_key(problem)
        if key is None:
            continue

        failed = submission.get("verdict") not in (None, "OK")
        rating = problem.get("rating")
        for tag in problem.get("tags") or []:
            entry = stats.setdefault(tag, {
                "failed_problems": set(),
                "attempted_problems": set(),
                "ratings": [],
                "failed_submissions": 0,
                "ok_submissions": 0,
            })
            entry["attempted_problems"].add(key)
            if failed:
                entry["failed_problems"].add(key)
                entry["failed_submissions"] += 1
            else:
                entry["ok_submissions"] += 1
            if rating:
                entry["ratings"].append(rating)

    def make_entry(tag: str, entry: Dict[str, Any], use_failed: bool) -> Dict[str, Any]:
        count = len(entry["failed_problems"] if use_failed else entry["attempted_problems"])
        ratings = entry["ratings"]
        result = {
            "tag": tag,
            "count": count,
            "failedSubmissions": entry["failed_submissions"],
            "okSubmissions": entry["ok_submissions"],
            "attemptedProblems": len(entry["attempted_problems"]),
        }
        if ratings:
            result["avgRating"] = round(sum(ratings) / len(ratings))
        return result

    weak_tags = [
        make_entry(tag, entry, use_failed=True)
        for tag, entry in stats.items()
        if entry["failed_problems"]
    ]

    # A user with no failures still deserves a data-driven starting point.
    if not weak_tags:
        weak_tags = [
            make_entry(tag, entry, use_failed=False)
            for tag, entry in stats.items()
        ]

    weak_tags.sort(
        key=lambda item: (
            -item["count"],
            -(item.get("avgRating") or 0),
            item["tag"],
        )
    )
    return weak_tags[:5]


def generate_rating_analysis(
    handle: str,
    rating_history: List[Dict[str, Any]],
    submissions: Optional[List[Dict[str, Any]]] = None,
    include_prediction: bool = True,
) -> Dict[str, Any]:
    """Generate a structured rating trajectory analysis."""
    rating_history = sort_rating_history(rating_history)
    ratings = [r["newRating"] for r in rating_history if "newRating" in r]

    if not ratings:
        raise ValueError(f"No rating history found for {handle}")

    current = ratings[-1]
    max_rating = max(ratings)
    total = len(ratings)

    # Trend
    if total >= 2:
        delta = ratings[-1] - ratings[0]
        if delta > 50:
            trend = TrendDirection.IMPROVING
        elif delta < -50:
            trend = TrendDirection.DECLINING
        else:
            trend = TrendDirection.STABLE
    else:
        trend = TrendDirection.UNKNOWN

    # Volatility
    diffs = [abs(ratings[i] - ratings[i - 1]) for i in range(1, len(ratings))]
    avg_delta = sum(diffs) / len(diffs) if diffs else 0
    volatility = "high" if avg_delta > 100 else "medium" if avg_delta > 50 else "low"

    # Major drops and gains
    major_drops = []
    major_gains = []
    for i, record in enumerate(rating_history):
        if i == 0 or "newRating" not in record:
            continue
        previous = rating_history[i - 1].get("newRating")
        if previous is None:
            continue
        change = record["newRating"] - previous
        event = {
            "contestId": record.get("contestId"),
            "contestName": record.get("contestName"),
            "oldRating": record.get("oldRating", previous),
            "newRating": record["newRating"],
            "change": change,
        }
        if change <= -50:
            major_drops.append(event)
        elif change >= 50:
            major_gains.append(event)

    weak_tags = build_weak_tags(submissions or [])

    prediction = None
    if include_prediction and len(ratings) >= 2:
        try:
            from ..predict import predict_rating

            prediction = predict_rating(ratings)
        except Exception as e:
            print(f"[analysis] Prediction failed: {e}")

    return {
        "handle": handle,
        "currentRating": current,
        "maxRating": max_rating,
        "trend": trend.value,
        "volatility": volatility,
        "volatilityScore": avg_delta,
        "totalContests": total,
        "ratingHistory": ratings,
        "contestDetails": rating_history,
        "majorDrops": major_drops,
        "majorGains": major_gains,
        "weakTags": weak_tags,
        "predictions": prediction or {},
    }
