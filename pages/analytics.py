"""Analytics page for StudySync quiz scores, flashcard mastery, and planner progress."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from modules.styles import render_empty_state, render_page_header


def render(state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Render study progress metrics, quiz score trend, and review topics."""
    if state is None:
        state = st.session_state.get("studysync_state", {})

    render_page_header(
        title="Study Analytics",
        subtitle="Track your quiz accuracy over time, flashcard mastery, and concepts needing review.",
        badge="Analytics",
    )

    quiz_history: list[dict[str, Any]] = state.get("quiz_history", [])
    flashcards: list[dict[str, Any]] = state.get("flashcards", [])
    plan_tasks: list[dict[str, Any]] = state.get("study_plan", {}).get("tasks", [])

    avg_score = (
        round(sum(float(item.get("score_pct", 0.0)) for item in quiz_history) / len(quiz_history), 1)
        if quiz_history
        else 0.0
    )
    mastered_cards = sum(1 for c in flashcards if c.get("mastered"))
    total_cards = len(flashcards)
    done_tasks = sum(1 for t in plan_tasks if t.get("completed"))

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(
                f'<div class="ss-metric-value">{len(quiz_history)}</div>'
                f'<div class="ss-metric-label">Quizzes Completed</div>',
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                f'<div class="ss-metric-value">{avg_score}%</div>'
                f'<div class="ss-metric-label">Average Quiz Score</div>',
                unsafe_allow_html=True,
            )
        with c3:
            st.markdown(
                f'<div class="ss-metric-value">{mastered_cards} / {total_cards}</div>'
                f'<div class="ss-metric-label">Flashcards Mastered</div>',
                unsafe_allow_html=True,
            )
        with c4:
            st.markdown(
                f'<div class="ss-metric-value">{done_tasks} / {len(plan_tasks)}</div>'
                f'<div class="ss-metric-label">Study Sessions Done</div>',
                unsafe_allow_html=True,
            )

    if not quiz_history:
        render_empty_state(
            title="No Quiz History Yet",
            message="Complete a practice quiz in the Quiz tab to see your score chart and concepts to review.",
        )
        return state

    with st.container(border=True):
        st.subheader("Quiz Score Trend")
        df = pd.DataFrame(
            [
                {
                    "Attempt": f"#{i + 1} ({row.get('timestamp', '')})",
                    "Score (%)": float(row.get("score_pct", 0.0)),
                }
                for i, row in enumerate(quiz_history)
            ]
        )
        fig = px.line(
            df,
            x="Attempt",
            y="Score (%)",
            markers=True,
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(20,26,41,0.6)",
            font_color="#F1F5F9",
            yaxis=dict(range=[0, 105]),
        )
        fig.update_traces(line=dict(color="#34D399", width=3), marker=dict(color="#6EE7B7", size=8))
        st.plotly_chart(fig, use_container_width=True)

    missed_counts: dict[str, int] = {}
    for attempt in quiz_history:
        for concept in attempt.get("missed_concepts", []):
            name = str(concept).strip()
            if name:
                missed_counts[name] = missed_counts.get(name, 0) + 1

    with st.container(border=True):
        st.subheader("Concepts to Review")
        if not missed_counts:
            st.write("No missed concepts recorded yet—great job!")
        else:
            sorted_missed = sorted(missed_counts.items(), key=lambda x: x[1], reverse=True)
            for concept_name, count in sorted_missed:
                st.write(f"• **{concept_name}** — missed {count} time(s)")

    return state