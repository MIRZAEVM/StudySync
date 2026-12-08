"""Interactive Quiz page for StudySync."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import streamlit as st

from modules.gemini_analyzer import generate_quiz_with_gemini
from modules.quiz_engine import grade_quiz
from modules.styles import render_empty_state, render_page_header

OPTION_LETTERS = ["A", "B", "C", "D", "E", "F"]


def render(state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Render multiple-choice questions, answering, and grading."""
    if state is None:
        state = st.session_state.get("studysync_state", {})

    materials = state.get("materials", {})
    source_name = materials.get("source_name", "")
    concepts = materials.get("concepts", [])
    sentences = materials.get("sentences", [])

    render_page_header(
        title="Practice Quiz",
        subtitle="Generate multiple-choice questions and clear explanations from your PDF.",
        badge="Quiz Mode",
    )

    if not concepts and not sentences and not materials.get("raw_text"):
        render_empty_state(
            title="No Study Material Found",
            message="Upload and analyze a PDF in the Upload PDF tab first to generate quiz questions.",
        )
        return state

    with st.container(border=True):
        st.subheader("Quiz Setup")
        if source_name:
            st.caption(f"Source PDF: {source_name}")

        col1, col2 = st.columns([2, 1])
        with col1:
            num_q = st.slider(
                "Number of Questions",
                min_value=3,
                max_value=10,
                value=5,
                step=1,
                key="quiz_num_questions",
            )
        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            start_clicked = st.button("Generate New Quiz", type="primary", use_container_width=True)

    if "quiz_session" not in st.session_state or start_clicked:
        seed_val = st.session_state.get("quiz_seed", 1) + (1 if start_clicked else 0)
        st.session_state["quiz_seed"] = seed_val
        with st.spinner("Analyzing lecture and writing questions..."):
            try:
                built_questions = generate_quiz_with_gemini(
                    materials, num_questions=num_q, seed=seed_val
                )
            except Exception as exc:
                st.error(f"Could not generate quiz: {exc}")
                built_questions = []

        st.session_state["quiz_session"] = {
            "questions": built_questions,
            "answers": {},
            "submitted": False,
            "result": None,
        }

    quiz_session = st.session_state["quiz_session"]
    questions = quiz_session.get("questions", [])
    saved_answers: dict[str, str] = quiz_session.setdefault("answers", {})

    if not questions:
        render_empty_state(
            title="No Questions Generated Yet",
            message="Make sure GEMINI_API_KEY is set and click Generate New Quiz.",
        )
        return state

    seed_prefix = st.session_state.get("quiz_seed", 1)
    explanation_lookup = {q["id"]: q.get("explanation", "") for q in questions}

    for idx, q in enumerate(questions, start=1):
        qid = q["id"]
        selected_val = saved_answers.get(qid)

        with st.container(border=True):
            st.caption(f"Question {idx} of {len(questions)}")
            st.markdown(f"#### {q['question']}")

            for opt_idx, option_text in enumerate(q["options"]):
                letter = OPTION_LETTERS[opt_idx] if opt_idx < len(OPTION_LETTERS) else str(opt_idx + 1)
                is_selected = selected_val == option_text

                clicked = st.button(
                    f"{letter}.  {option_text}",
                    key=f"quiz_opt_{seed_prefix}_{qid}_{opt_idx}",
                    type="primary" if is_selected else "secondary",
                    use_container_width=True,
                )

                if clicked:
                    saved_answers[qid] = option_text
                    st.rerun()

    submit_clicked = st.button("Submit Quiz", type="primary", key="quiz_submit_btn")

    if submit_clicked:
        result = grade_quiz(questions, saved_answers)
        quiz_session["submitted"] = True
        quiz_session["result"] = result

        history = state.setdefault("quiz_history", [])
        if isinstance(history, list):
            history.append(
                {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "source_name": source_name or "Uploaded PDF",
                    "score_pct": result["score_pct"],
                    "correct": result["correct"],
                    "total": result["total"],
                    "missed_concepts": result["missed_concepts"],
                }
            )

    if quiz_session.get("submitted") and quiz_session.get("result"):
        res = quiz_session["result"]
        with st.container(border=True):
            st.subheader("Quiz Results")
            m1, m2, m3 = st.columns(3)
            with m1:
                st.markdown(
                    f'<div class="ss-metric-value">{res["score_pct"]}%</div>'
                    f'<div class="ss-metric-label">Score</div>',
                    unsafe_allow_html=True,
                )
            with m2:
                st.markdown(
                    f'<div class="ss-metric-value">{res["correct"]} / {res["total"]}</div>'
                    f'<div class="ss-metric-label">Correct Answers</div>',
                    unsafe_allow_html=True,
                )
            with m3:
                missed_count = len(res["missed_concepts"])
                st.markdown(
                    f'<div class="ss-metric-value">{missed_count}</div>'
                    f'<div class="ss-metric-label">Concepts to Review</div>',
                    unsafe_allow_html=True,
                )

            st.markdown("---")
            for i, item in enumerate(res["details"], start=1):
                if item["is_correct"]:
                    st.success(f"Q{i}: Correct — **{item['answer']}**")
                else:
                    st.error(
                        f"Q{i}: Your answer: **{item['chosen']}** | Correct answer: **{item['answer']}**"
                    )
                exp_text = explanation_lookup.get(item.get("id", ""), "")
                if exp_text:
                    st.markdown(
                        f'<div style="color: #FFFFFF; text-shadow: none; font-size: 0.92rem; '
                        f'line-height: 1.55; margin-bottom: 0.75rem;">'
                        f'{exp_text}</div>',
                        unsafe_allow_html=True,
                    )

    return state