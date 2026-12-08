"""Shared dark-theme CSS and UI helpers for StudySync."""

from __future__ import annotations

import streamlit as st


def inject_base_styles() -> None:
    """Inject StudySync dark theme, green selection glow, and left-aligned buttons."""
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #0B0F17;
            color: #FFFFFF;
        }

        [data-testid="stSidebar"] {
            background-color: #0E131D;
            border-right: 1px solid rgba(255, 255, 255, 0.08);
        }

        .ss-page-header {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 1rem;
            padding: 1.1rem 1.35rem;
            margin-bottom: 1.25rem;
            border-radius: 14px;
            background: #131824;
            border: 1px solid rgba(52, 211, 153, 0.28);
        }

        .ss-page-title {
            font-size: 1.75rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: #FFFFFF;
            margin: 0;
        }

        .ss-page-subtitle {
            font-size: 0.95rem;
            color: #CBD5E1;
            margin-top: 0.3rem;
        }

        .ss-badge {
            display: inline-block;
            padding: 0.3rem 0.75rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            color: #6EE7B7;
            background: rgba(16, 185, 129, 0.16);
            border: 1px solid rgba(52, 211, 153, 0.55);
            box-shadow: 0 0 14px rgba(52, 211, 153, 0.35);
            white-space: nowrap;
        }

        .ss-empty-card {
            padding: 1.5rem;
            border-radius: 14px;
            background: #131824;
            border: 1px solid rgba(255, 255, 255, 0.1);
            margin-top: 0.75rem;
        }

        .ss-empty-title {
            font-size: 1.15rem;
            font-weight: 700;
            color: #FFFFFF;
            margin-bottom: 0.35rem;
        }

        .ss-empty-message {
            font-size: 0.95rem;
            color: #CBD5E1;
        }

        /* Left-align text inside Streamlit buttons and quiz choices */
        div.stButton > button,
        div.stButton > button > div,
        div.stButton > button p {
            text-align: left !important;
            justify-content: flex-start !important;
        }

        div.stButton > button {
            width: 100%;
            border-radius: 10px;
            color: #FFFFFF !important;
        }

        div.stButton > button[kind="primary"] {
            background-color: #065F46 !important;
            color: #FFFFFF !important;
            border: 1px solid #34D399 !important;
            box-shadow: 0 0 16px rgba(52, 211, 153, 0.45) !important;
            font-weight: 600;
        }

        div.stButton > button[kind="primary"]:hover {
            background-color: #047857 !important;
            border-color: #6EE7B7 !important;
            box-shadow: 0 0 20px rgba(52, 211, 153, 0.65) !important;
        }

        div.stButton > button[kind="secondary"] {
            background-color: #131824 !important;
            color: #FFFFFF !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
        }

        div.stButton > button[kind="secondary"]:hover {
            border-color: rgba(52, 211, 153, 0.65) !important;
            box-shadow: 0 0 12px rgba(52, 211, 153, 0.3) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str = "", badge: str = "") -> None:
    """Render a consistent top card header for StudySync pages."""
    badge_html = f'<div class="ss-badge">{badge}</div>' if badge else ""
    subtitle_html = f'<div class="ss-page-subtitle">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="ss-page-header">
            <div>
                <h1 class="ss-page-title">{title}</h1>
                {subtitle_html}
            </div>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, message: str) -> None:
    """Render a clean placeholder card when no data is available yet."""
    st.markdown(
        f"""
        <div class="ss-empty-card">
            <div class="ss-empty-title">{title}</div>
            <div class="ss-empty-message">{message}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )