"""Dashboard overview page for StudySync."""

from __future__ import annotations

from datetime import date
from typing import Any

import streamlit as st

from modules.styles import render_empty_state, render_page_header


def render(state: dict[str, Any] | None = None) -> None:
    """Render live StudySync overview metrics and status cards."""
    if state is None:
        state = st.session_state.get("studysync_state", {})

    render_page_header(
        title="Welcome back to StudySync",
        subtitle="Your offline exam-prep workspace for lecture PDFs, quizzes, flashcards, and study schedules.",
        badge="Dashboard",
    )

    materials = state.get("materials", {})
    source_name = materials.get("source_name", "")
    concepts = materials.get("concepts", [])
    flashcards: list[dict[str, Any]] = state.get("flashcards", [])
    quiz_history: list[dict[str, Any]] = state.get("quiz_history", [])
    plan_data: dict[str, Any] = state.get("study_plan", {})
    plan_tasks: list[dict[str, Any]] = plan_data.get("tasks", [])

    mastered_cards = sum(1 for c in flashcards if c.get("mastered"))
    avg_score = (
        round(sum(float(q.get("score_pct", 0.0)) for q in quiz_history) / len(quiz_history), 1)
        if quiz_history
        else 0.0
    )
    completed_tasks = sum(1 for t in plan_tasks if t.get("completed"))

    with st.container(border=True):
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.markdown(
                f'<div class="ss-metric-value">{len(concepts)}</div>'
                f'<div class="ss-metric-label">Extracted Concepts</div>',
                unsafe_allow_html=True,
            )
        with m2:
            st.markdown(
                f'<div class="ss-metric-value">{mastered_cards} / {len(flashcards)}</div>'
                f'<div class="ss-metric-label">Flashcards Mastered</div>',
                unsafe_allow_html=True,
            )
        with m3:
            st.markdown(
                f'<div class="ss-metric-value">{avg_score}%</div>'
                f'<div class="ss-metric-label">Avg Quiz Score</div>',
                unsafe_allow_html=True,
            )
        with m4:
            st.markdown(
                f'<div class="ss-metric-value">{completed_tasks} / {len(plan_tasks)}</div>'
                f'<div class="ss-metric-label">Planner Sessions Done</div>',
                unsafe_allow_html=True,
            )

    if not source_name and not concepts:
        render_empty_state(
            title="No PDF Loaded Yet",
            message="Upload a PDF in the Upload PDF tab to extract key concepts, generate quizzes, and build flashcards.",
        )
    else:
        with st.container(border=True):
            st.subheader("Active Study Material")
            st.markdown(
                f'<div style="color:#6EE7B7; font-weight:600; margin-bottom:0.4rem;">PDF: <code>{source_name}</code></div>',
                unsafe_allow_html=True,
            )
            if concepts:
                concept_preview = ", ".join(
                    str(c.get("term") or c.get("concept") or c) if isinstance(c, dict) else str(c)
                    for c in concepts[:12]
                )
                st.write(f"**Key Concepts:** {concept_preview}")

    with st.container(border=True):
        st.subheader("Exam & Study Status")
        exam_name = plan_data.get("exam_name", "")
        exam_date_str = plan_data.get("exam_date", "")
        if exam_name and exam_date_str:
            days_text = ""
            try:
                days_left = (date.fromisoformat(str(exam_date_str)) - date.today()).days
                days_text = f" ({max(0, days_left)} day(s) remaining)"
            except ValueError:
                pass
            st.write(f"**Upcoming Exam:** {exam_name} — **{exam_date_str}**{days_text}")
        else:
            st.write("No upcoming exam schedule set yet.")

        if quiz_history:
            latest = quiz_history[-1]
            st.caption(
                f"Latest Quiz: {latest.get('score_pct', 0)}% ({latest.get('correct', 0)}/{latest.get('total', 0)}) on {latest.get('timestamp', '')}"
            )