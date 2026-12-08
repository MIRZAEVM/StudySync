"""Offline exam schedule generator for StudySync."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any


def build_study_schedule(
    exam_name: str,
    exam_date: date,
    daily_minutes: int,
    concepts: list[Any],
    today: date | None = None,
) -> list[dict[str, Any]]:
    """Create a day-by-day revision plan leading up to exam_date."""
    start_day = today or date.today()
    days_until = max(1, (exam_date - start_day).days)

    clean_concepts: list[str] = []
    for item in concepts:
        term = (
            str(item.get("term") or item.get("concept") or item.get("name") or "").strip()
            if isinstance(item, dict)
            else str(item).strip()
        )
        if term and term not in clean_concepts:
            clean_concepts.append(term)

    if not clean_concepts:
        clean_concepts = ["Core Lecture Concepts", "Practice Quiz Review", "Flashcard Recall"]

    schedule: list[dict[str, Any]] = []
    for day_offset in range(days_until):
        current_day = start_day + timedelta(days=day_offset)
        topic_slice = [
            clean_concepts[(day_offset * 2 + i) % len(clean_concepts)]
            for i in range(min(2, len(clean_concepts)))
        ]
        schedule.append(
            {
                "id": f"plan_{day_offset + 1}",
                "exam_name": exam_name.strip() or "Upcoming Exam",
                "date": current_day.isoformat(),
                "minutes": daily_minutes,
                "topics": topic_slice,
                "completed": False,
            }
        )

    return schedule