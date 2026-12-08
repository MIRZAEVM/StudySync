"""Main entry point for StudySync with mandatory login and per-user SQLite data."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import streamlit as st
from streamlit_option_menu import option_menu


def _load_project_env() -> None:
    """Load GEMINI_API_KEY from .env next to app.py if not already set."""
    if os.getenv("GEMINI_API_KEY", "").strip():
        return
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or not line.startswith("GEMINI_API_KEY="):
            continue
        val = line.split("=", 1)[1].strip().strip('"').strip("'")
        if val:
            os.environ["GEMINI_API_KEY"] = val
        break


_load_project_env()

from modules.auth import authenticate_user, register_user  # noqa: E402
from modules.storage import load_state, save_state  # noqa: E402
from modules.styles import inject_base_styles  # noqa: E402
import pages.analytics as analytics  # noqa: E402
import pages.dashboard as dashboard  # noqa: E402
import pages.flashcards as flashcards  # noqa: E402
import pages.planner_page as planner_page  # noqa: E402
import pages.quiz as quiz  # noqa: E402
import pages.settings_page as settings_page  # noqa: E402
import pages.upload as upload  # noqa: E402

NAV_ITEMS: list[tuple[str, str]] = [
    ("Dashboard", "house"),
    ("Upload PDF", "file-earmark-arrow-up"),
    ("Quiz", "question-circle"),
    ("Flashcards", "card-text"),
    ("Exam Planner", "calendar-check"),
    ("Analytics", "bar-chart-line"),
    ("Settings", "gear"),
]


def _reset_session_for_user(username: str) -> dict[str, Any]:
    """Reset session caches and load a clean state for the authenticated user."""
    for key in [
        "studysync_state",
        "loaded_for_user",
        "active_page",
        "quiz_session",
        "quiz_seed",
        "fc_index",
        "fc_flipped",
    ]:
        st.session_state.pop(key, None)

    fresh_state = load_state(username)
    st.session_state["current_user"] = username
    st.session_state["loaded_for_user"] = username
    st.session_state["studysync_state"] = fresh_state
    st.session_state["active_page"] = "Dashboard"
    return fresh_state


def _render_login_gate() -> None:
    """Block app access until the user logs in with username and password."""
    st.markdown(
        """
        <div style="max-width: 460px; margin: 2.5rem auto 1rem auto;">
            <div style="font-size: 2rem; font-weight: 800; letter-spacing: -0.02em; color: #FFFFFF;">
                StudySync
            </div>
            <div style="font-size: 0.95rem; color: #9CA3AF; margin-top: 0.25rem;">
                Log in with your username and password. Every profile keeps its own separate data.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, mid_col, _ = st.columns([1, 1.3, 1])
    with mid_col:
        with st.container(border=True):
            login_tab, signup_tab = st.tabs(["Log In", "Create Profile"])

            with login_tab:
                with st.form("login_form"):
                    username = st.text_input("Username", placeholder="Enter username")
                    password = st.text_input("Password", type="password", placeholder="Enter password")
                    if st.form_submit_button("Log In", type="primary", use_container_width=True):
                        ok, result = authenticate_user(username, password)
                        if ok:
                            _reset_session_for_user(result)
                            st.rerun()
                        else:
                            st.error(result)

            with signup_tab:
                with st.form("signup_form", clear_on_submit=True):
                    new_user = st.text_input("Username", placeholder="Choose username")
                    new_pass = st.text_input("Password", type="password", placeholder="At least 4 characters")
                    confirm_pass = st.text_input("Confirm Password", type="password", placeholder="Repeat password")
                    if st.form_submit_button("Create Profile", type="primary", use_container_width=True):
                        if new_pass != confirm_pass:
                            st.error("Passwords do not match.")
                        else:
                            ok, msg = register_user(new_user, new_pass)
                            if ok:
                                st.success(msg)
                            else:
                                st.error(msg)


def main() -> None:
    """Require login on every open, then render the logged-in user's workspace."""
    st.set_page_config(
        page_title="StudySync | Exam Prep Dashboard",
        page_icon="📘",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_base_styles()

    current_user = st.session_state.get("current_user")
    if not current_user:
        _render_login_gate()
        return

    if st.session_state.get("loaded_for_user") != current_user or "studysync_state" not in st.session_state:
        state = _reset_session_for_user(current_user)
    else:
        state = st.session_state["studysync_state"]

    labels = [label for label, _ in NAV_ITEMS]
    icons = [icon for _, icon in NAV_ITEMS]
    current_page = st.session_state.get("active_page", "Dashboard")
    default_idx = labels.index(current_page) if current_page in labels else 0

    with st.sidebar:
        st.markdown(
            f"""
            <div style="margin-bottom: 1rem;">
                <div style="font-size: 1.5rem; font-weight: 800; letter-spacing: -0.02em; color: #F9FAFB;">
                    StudySync
                </div>
                <div style="font-size: 0.85rem; color: #9CA3AF; margin-top: 0.1rem;">
                    Offline Exam Prep Suite
                </div>
                <div style="font-size: 0.85rem; color: #6EE7B7; font-weight: 600; margin-top: 0.45rem;">
                    @{current_user}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected = option_menu(
            menu_title=None,
            options=labels,
            icons=icons,
            default_index=default_idx,
            styles={
                "container": {
                    "padding": "0!important",
                    "background-color": "transparent",
                },
                "icon": {
                    "color": "#C4B5FD",
                    "font-size": "1rem",
                },
                "nav-link": {
                    "font-size": "0.95rem",
                    "font-weight": "500",
                    "color": "#E5E7EB",
                    "background-color": "#131722",
                    "border-radius": "10px",
                    "padding": "0.65rem 0.9rem",
                    "margin-bottom": "0.45rem",
                    "border": "1px solid rgba(255, 255, 255, 0.08)",
                    "transition": "all 0.2s ease",
                },
                "nav-link-selected": {
                    "background-color": "#5B21B6",
                    "color": "#FFFFFF",
                    "font-weight": "600",
                    "border": "1px solid rgba(167, 139, 250, 0.65)",
                    "box-shadow": "0 0 14px rgba(139, 92, 246, 0.45)",
                },
            },
        )

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Log Out", use_container_width=True, key="logout_btn"):
            save_state(state, username=current_user)
            for key in [
                "current_user",
                "studysync_state",
                "loaded_for_user",
                "active_page",
                "quiz_session",
                "quiz_seed",
                "fc_index",
                "fc_flipped",
            ]:
                st.session_state.pop(key, None)
            st.rerun()

    if selected != current_page:
        st.session_state["active_page"] = selected
        st.rerun()

    page_renderers = {
        "Dashboard": dashboard.render,
        "Upload PDF": upload.render,
        "Quiz": quiz.render,
        "Flashcards": flashcards.render,
        "Exam Planner": planner_page.render,
        "Analytics": analytics.render,
        "Settings": settings_page.render,
    }

    renderer = page_renderers.get(selected, dashboard.render)
    updated_state = renderer(state)
    if isinstance(updated_state, dict):
        st.session_state["studysync_state"] = updated_state
        save_state(updated_state, username=current_user)


if __name__ == "__main__":
    main()