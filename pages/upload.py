"""Upload PDF page for StudySync with Gemini lecture analysis."""

from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any

import streamlit as st
from pypdf import PdfReader

from modules.gemini_analyzer import analyze_pdf_with_gemini
from modules.styles import render_empty_state, render_page_header


def _extract_pdf_text(file_bytes: bytes) -> str:
    """Extract text from every page of the uploaded PDF."""
    reader = PdfReader(io.BytesIO(file_bytes))
    chunks: list[str] = []
    for page in reader.pages:
        txt = (page.extract_text() or "").strip()
        if txt:
            txt = re.sub(r"\s+", " ", txt)
            chunks.append(txt)
    return "\n\n".join(chunks)


def render(state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Render PDF uploader and analyze uploaded PDFs with Gemini."""
    if state is None:
        state = st.session_state.get("studysync_state", {})

    render_page_header(
        title="Upload PDF",
        subtitle="Upload lecture slides or a syllabus PDF to analyze concepts and build study material.",
        badge="PDF Extractor",
    )

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"],
        help="Upload a text-based lecture or syllabus PDF (up to 200MB).",
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        if st.button("Extract Key Concepts", type="primary"):
            with st.spinner("Reading PDF and analyzing concepts..."):
                try:
                    raw_text = _extract_pdf_text(file_bytes)
                    analyzed_data = analyze_pdf_with_gemini(raw_text, uploaded_file.name)

                    state["materials"] = {
                        "source_name": uploaded_file.name,
                        "concepts": analyzed_data["concepts"],
                        "concept_explanations": analyzed_data["concept_explanations"],
                        "sentences": analyzed_data["sentences"],
                        "raw_text": raw_text,
                        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "used_gemini": True,
                    }
                    state["flashcards"] = []
                    st.session_state["studysync_state"] = state
                    st.session_state.pop("quiz_session", None)
                    st.session_state.pop("fc_index", None)
                    st.success(f"Analyzed {uploaded_file.name} and extracted key concepts.")
                except Exception as exc:
                    st.error(f"Could not analyze PDF: {exc}")

    materials = state.get("materials", {})
    concepts = [str(c).strip() for c in materials.get("concepts", []) if str(c).strip()]
    source_name = materials.get("source_name", "")

    if not concepts and not source_name:
        render_empty_state(
            title="No PDF Loaded Yet",
            message="Upload a PDF and click Extract Key Concepts to analyze it.",
        )
        return state

    with st.container(border=True):
        if source_name:
            st.markdown(
                f'<div style="margin-bottom: 0.65rem; color: #6EE7B7; font-weight: 600; '
                f'text-shadow: 0 0 10px rgba(52, 211, 153, 0.35);">Loaded PDF: <code>{source_name}</code></div>',
                unsafe_allow_html=True,
            )

        st.subheader("Key Concepts")
        if not concepts:
            st.write("No key concepts were extracted from this file.")
        else:
            concept_list_text = ", ".join(concepts)
            st.markdown(
                f"""
                <div style="padding: 0.85rem 1rem; border-radius: 10px; background: #182628;
                            border: 1px solid rgba(52, 211, 153, 0.35); color: #6EE7B7;
                            font-size: 1rem; line-height: 1.65; font-weight: 500;
                            text-shadow: 0 0 10px rgba(52, 211, 153, 0.35);">
                    {concept_list_text}
                </div>
                """,
                unsafe_allow_html=True,
            )

    return state