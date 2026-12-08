"""Exam Planner page for StudySync."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import streamlit as st

from modules.planner import build_study_schedule
from modules.styles import render_empty_state, render_page_header


def render(state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Render exam date setup, daily study schedule generation, and task checkboxes."""
    if state is None:
        state = st.session_state.get("studysync_state", {})

    render_page_header(
        title="Exam Planner",
        subtitle="Build a focused daily revision schedule from your exam date and extracted concepts.",
        badge="Study Schedule",
    )

    materials = state.get("materials", {})
    concepts = materials.get("concepts", [])
    plan_data: dict[str, Any] = state.setdefault(
        "study_plan",
        {"exam_name": "", "exam_date": (date.today() + timedelta(days=7)).isoformat(), "tasks": []},
    )

    with st.container(border=True):
        st.subheader("Plan Parameters")
        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            exam_name = st.text_input(
                "Exam or Course Name",
                value=plan_data.get("exam_name", ""),
                placeholder="e.g., Midterm Exam — Social Consequences of Modernization",
                key="planner_exam_name",
            )
        with c2:
            default_date = date.today() + timedelta(days=7)
            try:
                saved_dt = date.fromisoformat(str(plan_data.get("exam_date", "")))
                if saved_dt > date.today():
                    default_date = saved_dt
            except ValueError:
                pass
            exam_date = st.date_input(
                "Exam Date",
                value=default_date,
                min_value=date.today() + timedelta(days=1),
                key="planner_exam_date",
            )
        with c3:
            daily_mins = st.number_input(
                "Daily Study (mins)",
                min_value=15,
                max_value=360,
                value=int(plan_data.get("daily_minutes", 45)),
                step=15,
                key="planner_daily_mins",
            )

        if st.button("Generate Study Plan", type="primary"):
            tasks = build_study_schedule(
                exam_name=exam_name,
                exam_date=exam_date,
                daily_minutes=int(daily_mins),
                concepts=concepts if isinstance(concepts, list) else [],
            )
            plan_data["exam_name"] = exam_name.strip() or "Upcoming Exam"
            plan_data["exam_date"] = exam_date.isoformat()
            plan_data["daily_minutes"] = int(daily_mins)
            plan_data["tasks"] = tasks
            st.success(f"Generated a {len(tasks)}-day study plan.")

    tasks: list[dict[str, Any]] = plan_data.get("tasks", [])
    if not tasks:
        render_empty_state(
            title="No Study Plan Created Yet",
            message="Enter your exam name and date above, then click Generate Study Plan.",
        )
        return state

    completed_count = sum(1 for t in tasks if t.get("completed"))

    with st.container(border=True):
        st.subheader(f"{plan_data.get('exam_name', 'Upcoming Exam')} — Exam Date: {plan_data.get('exam_date', '')}")
        st.caption(f"Completed sessions: {completed_count} / {len(tasks)}")

        for idx, task in enumerate(tasks):
            topic_str = ", ".join(task.get("topics", []))
            label = f"{task['date']}  •  {task['minutes']} min  •  Topics: {topic_str}"
            checked = st.checkbox(
                label,
                value=bool(task.get("completed", False)),
                key=f"planner_task_{task.get('id', idx)}",
            )
            task["completed"] = checked

    return state