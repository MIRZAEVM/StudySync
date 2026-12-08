"""Interactive Flashcards page for StudySync."""

from __future__ import annotations

from typing import Any

import streamlit as st

from modules.gemini_analyzer import _get_client, _generate_with_retry, _strip_json_fences
from modules.styles import render_empty_state, render_page_header


def _lookup_explanation(
    concept: str,
    explanations: dict[str, str],
    sentences: list[str],
    source_name: str,
) -> str:
    """Find a real definition/explanation for a concept from Gemini analysis."""
    if isinstance(explanations, dict):
        if concept in explanations and str(explanations[concept]).strip():
            return str(explanations[concept]).strip()

        lower_map = {str(k).strip().lower(): str(v).strip() for k, v in explanations.items() if str(v).strip()}
        c_low = concept.strip().lower()
        if c_low in lower_map:
            return lower_map[c_low]
        for k_low, val in lower_map.items():
            if c_low and (c_low in k_low or k_low in c_low):
                return val

    c_low = concept.strip().lower()
    for sent in sentences or []:
        s_clean = str(sent).strip()
        if c_low and c_low in s_clean.lower():
            return s_clean

    if sentences:
        return str(sentences[0]).strip()

    if source_name:
        return f"Key lecture topic from {source_name}."
    return "Key lecture concept from your uploaded PDF."


def _generate_definitions_for_concepts(
    concepts: list[str], source_name: str
) -> dict[str, str]:
    """Generate concise definitions for concepts when missing from state."""
    if not concepts:
        return {}
    try:
        client = _get_client()
        prompt = f"""
Provide a clear, concise 1-2 sentence definition or explanation in plain English for each of these concepts from "{source_name or "the lecture"}".

Return ONLY valid JSON matching this exact structure:
{{
  "concept_explanations": {{
    "Concept Name": "Clear 1-2 sentence explanation."
  }}
}}

Concepts:
{concepts[:15]}
""".strip()
        raw = _generate_with_retry(
            client=client,
            prompt=prompt,
            system_instruction="You write concise, accurate academic definitions in JSON.",
            temperature=0.25,
        )
        import json

        parsed = json.loads(_strip_json_fences(raw))
        raw_exp = parsed.get("concept_explanations") or {}
        if isinstance(raw_exp, dict):
            return {
                str(k).strip(): str(v).strip()
                for k, v in raw_exp.items()
                if str(k).strip() and str(v).strip()
            }
    except Exception:
        pass
    return {}


def _build_cards(materials: dict[str, Any], mastered_set: set[str]) -> list[dict[str, Any]]:
    """Build flashcard list from analyzed concepts and explanations."""
    concepts = [str(c).strip() for c in (materials.get("concepts") or []) if str(c).strip()]
    explanations = materials.get("concept_explanations") or {}
    sentences = [str(s).strip() for s in (materials.get("sentences") or []) if str(s).strip()]
    source_name = str(materials.get("source_name") or "").strip()

    if not concepts and sentences:
        concepts = [f"Takeaway {i}" for i in range(1, min(len(sentences), 10) + 1)]

    missing_concepts = [
        c
        for c in concepts
        if not (isinstance(explanations, dict) and str(explanations.get(c) or "").strip())
    ]
    if missing_concepts and not sentences:
        fetched = _generate_definitions_for_concepts(missing_concepts, source_name)
        merged = dict(explanations) if isinstance(explanations, dict) else {}
        merged.update(fetched)
        explanations = merged

    cards: list[dict[str, Any]] = []
    for idx, concept in enumerate(concepts, start=1):
        back_text = _lookup_explanation(concept, explanations, sentences, source_name)
        cards.append(
            {
                "id": f"fc_{idx}",
                "front": concept,
                "back": back_text,
                "mastered": concept in mastered_set,
            }
        )
    return cards


def render(state: dict[str, Any] | None = None) -> dict[str, Any]:
    """Render interactive flashcards with front/back flipping and mastery tracking."""
    if state is None:
        state = st.session_state.get("studysync_state", {})

    materials = state.get("materials", {})
    concepts = [str(c).strip() for c in (materials.get("concepts") or []) if str(c).strip()]
    sentences = [str(s).strip() for s in (materials.get("sentences") or []) if str(s).strip()]

    render_page_header(
        title="Flashcards",
        subtitle="Flip through concepts and definitions extracted from your lecture PDF.",
        badge="Active Recall",
    )

    if not concepts and not sentences:
        render_empty_state(
            title="No Flashcards Available",
            message="Upload and analyze a PDF in the Upload PDF tab first to generate flashcards.",
        )
        return state

    mastered_list = state.setdefault("mastered_concepts", [])
    if not isinstance(mastered_list, list):
        mastered_list = []
        state["mastered_concepts"] = mastered_list
    mastered_set = {str(x).strip() for x in mastered_list if str(x).strip()}

    cards = _build_cards(materials, mastered_set)
    state["flashcards"] = cards

    if "fc_index" not in st.session_state:
        st.session_state["fc_index"] = 0
    if "fc_flipped" not in st.session_state:
        st.session_state["fc_flipped"] = False

    idx = max(0, min(int(st.session_state["fc_index"]), len(cards) - 1))
    st.session_state["fc_index"] = idx
    is_flipped = bool(st.session_state["fc_flipped"])

    card = cards[idx]
    front_text = card["front"]
    back_text = card["back"]
    is_mastered = front_text in mastered_set

    with st.container(border=True):
        st.markdown(
            f'<div style="color: #34D399; font-weight: 600; font-size: 0.95rem; '
            f'margin-bottom: 0.6rem;">Card {idx + 1} of {len(cards)}</div>',
            unsafe_allow_html=True,
        )

        if not is_flipped:
            st.markdown(
                '<div style="color: #A78BFA; font-weight: 700; font-size: 0.85rem; '
                'letter-spacing: 0.04em; margin-bottom: 0.45rem;">FRONT (Concept)</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div style="color: #FFFFFF; font-size: 1.35rem; font-weight: 500; '
                f'margin-bottom: 0.85rem;">{front_text}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="color: #A78BFA; font-weight: 700; font-size: 0.85rem; '
                'letter-spacing: 0.04em; margin-bottom: 0.45rem;">BACK (PDF Definition & Summary)</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div style="color: #FFFFFF; font-size: 1.2rem; font-weight: 400; '
                f'line-height: 1.6; margin-bottom: 0.85rem;">{back_text}</div>',
                unsafe_allow_html=True,
            )

        status_label = "Mastered" if is_mastered else "Needs Review"
        st.markdown(
            f'<div style="color: #34D399; font-weight: 600; font-size: 0.92rem; '
            f'margin-bottom: 1rem;">Status: {status_label}</div>',
            unsafe_allow_html=True,
        )

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            if st.button("Previous", use_container_width=True, key="fc_prev_btn"):
                st.session_state["fc_index"] = (idx - 1) % len(cards)
                st.session_state["fc_flipped"] = False
                st.rerun()
        with c2:
            if st.button("Flip Card", type="primary", use_container_width=True, key="fc_flip_btn"):
                st.session_state["fc_flipped"] = not is_flipped
                st.rerun()
        with c3:
            master_btn_label = "Unmark Mastered" if is_mastered else "Mark Mastered"
            if st.button(master_btn_label, use_container_width=True, key="fc_master_btn"):
                if is_mastered:
                    mastered_list[:] = [x for x in mastered_list if str(x).strip() != front_text]
                else:
                    mastered_list.append(front_text)
                st.rerun()
        with c4:
            if st.button("Next", use_container_width=True, key="fc_next_btn"):
                st.session_state["fc_index"] = (idx + 1) % len(cards)
                st.session_state["fc_flipped"] = False
                st.rerun()

    return state