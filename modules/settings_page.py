"""Settings page for StudySync."""

from __future__ import annotations

import os
from typing import Any

import streamlit as st

from modules.styles import render_page_header


def render(state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Render API status and profile reset controls for the active user."""
    if state is None:
        state = st.session_state.get("studysync_state", {})

    render_page_header(
        title="Settings",
        subtitle="Check your Gemini API configuration and manage your current profile data.",
        badge="Preferences",
    )

    with st.container(border=True):
        st.subheader("Gemini API Status")
        has_key = bool(os.getenv("GEMINI_API_KEY", "").strip())
        if has_key:
            st.success("GEMINI_API_KEY is loaded and ready.")
        else:
            st.warning("GEMINI_API_KEY is not set. Add GEMINI_API_KEY=AIza... to .env.")

    with st.container(border=True):
        st.subheader("Profile Study Data")
        st.caption(
            "Clears only the currently logged-in user's extracted PDF, flashcards, quiz history, and planner tasks."
        )
        if st.button("Reset My Study Progress", type="secondary", key="settings_reset_btn"):
            fresh = {
                "materials": {},
                "flashcards": [],
                "mastered_concepts": [],
                "quiz_history": [],
                "planner_tasks": [],
            }
            st.session_state["studysync_state"] = fresh
            st.session_state.pop("quiz_session", None)
            st.session_state.pop("fc_index", None)
            st.session_state.pop("fc_flipped", None)
            st.success("Your study progress has been reset to 0.")
            return fresh

    return state