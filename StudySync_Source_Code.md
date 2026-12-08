# StudySync - Complete Source Code



# FILE: .streamlit/config.toml

```text
[theme]
base = "dark"
primaryColor = "#7C5CFF"
backgroundColor = "#0B0E14"
secondaryBackgroundColor = "#141A29"
textColor = "#F1F5F9"
font = "sans serif"

[client]
showSidebarNavigation = false
```


# FILE: app.py

```python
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
```


# FILE: modules/__init__.py

```python

```


# FILE: modules/auth.py

```python
"""Simple SQLite username/password login and per-user state storage for StudySync."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "studysync.db"


def _empty_user_state() -> dict[str, Any]:
    """Return a clean zero-progress state dictionary."""
    return {
        "materials": {},
        "flashcards": [],
        "mastered_concepts": [],
        "quiz_history": [],
        "planner_tasks": [],
    }


def _get_connection() -> sqlite3.Connection:
    """Open SQLite connection and create users and user_states tables if needed."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_states (
            username TEXT PRIMARY KEY,
            state_json TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
        )
        """
    )
    conn.commit()
    return conn


def normalize_username(raw_username: str) -> str:
    """Normalize username to lowercase letters, numbers, _, -, or dot."""
    cleaned = re.sub(r"[^a-zA-Z0-9_.-]", "", (raw_username or "").strip().lower())
    return cleaned[:32]


def _hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    """Hash password with PBKDF2-HMAC-SHA256 and a random per-user salt."""
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return salt.hex(), digest.hex()


def register_user(username: str, password: str) -> tuple[bool, str]:
    """Register a new profile in SQLite with empty zero-progress state."""
    norm_user = normalize_username(username)
    if len(norm_user) < 3:
        return False, "Username must be at least 3 characters (letters, numbers, _, -, .)."
    if len(password or "") < 4:
        return False, "Password must be at least 4 characters."

    salt_hex, hash_hex = _hash_password(password)
    initial_json = json.dumps(_empty_user_state(), ensure_ascii=False)

    try:
        with _get_connection() as conn:
            conn.execute(
                "INSERT INTO users (username, salt, password_hash) VALUES (?, ?, ?)",
                (norm_user, salt_hex, hash_hex),
            )
            conn.execute(
                "INSERT INTO user_states (username, state_json) VALUES (?, ?)",
                (norm_user, initial_json),
            )
            conn.commit()
    except sqlite3.IntegrityError:
        return False, f"Username '{norm_user}' already exists. Please log in."

    return True, f"Profile '{norm_user}' created. You can now log in."


def authenticate_user(username: str, password: str) -> tuple[bool, str]:
    """Authenticate username and password against SQLite users table."""
    norm_user = normalize_username(username)
    if not norm_user or not password:
        return False, "Enter both username and password."

    with _get_connection() as conn:
        row = conn.execute(
            "SELECT username, salt, password_hash FROM users WHERE username = ?",
            (norm_user,),
        ).fetchone()

    if row is None:
        return False, "Invalid username or password."

    _, actual_hash = _hash_password(password, salt_hex=str(row["salt"]))
    if not secrets.compare_digest(actual_hash, str(row["password_hash"])):
        return False, "Invalid username or password."

    return True, str(row["username"])


def load_user_state_from_db(username: str) -> dict[str, Any]:
    """Load saved state only for this specific username."""
    norm_user = normalize_username(username)
    fresh = _empty_user_state()
    if not norm_user:
        return fresh

    with _get_connection() as conn:
        row = conn.execute(
            "SELECT state_json FROM user_states WHERE username = ?",
            (norm_user,),
        ).fetchone()

    if row is None:
        return fresh

    try:
        parsed = json.loads(str(row["state_json"]))
        if isinstance(parsed, dict):
            for key, default_val in fresh.items():
                if isinstance(parsed.get(key), type(default_val)):
                    fresh[key] = parsed[key]
    except Exception:
        pass
    return fresh


def save_user_state_to_db(username: str, state: dict[str, Any]) -> None:
    """Save state into SQLite strictly under this username."""
    norm_user = normalize_username(username)
    if not norm_user or not isinstance(state, dict):
        return

    payload = json.dumps(state, ensure_ascii=False)
    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO user_states (username, state_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(username) DO UPDATE SET
                state_json = excluded.state_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (norm_user, payload),
        )
        conn.commit()
```


# FILE: modules/gemini_analyzer.py

```python
"""Google Gemini API analyzer for StudySync PDF study extraction and quiz generation."""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

MODELS_TO_TRY = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
MAX_TOTAL_SECONDS = 120.0
PER_REQUEST_TIMEOUT_MS = 45_000


def _load_dotenv_key() -> None:
    """Load GEMINI_API_KEY from project .env if not already set in environment."""
    if os.getenv("GEMINI_API_KEY", "").strip():
        return

    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.is_file():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        cleaned = line.strip()
        if not cleaned or cleaned.startswith("#"):
            continue
        if cleaned.startswith("GEMINI_API_KEY="):
            value = cleaned.split("=", 1)[1].strip().strip('"').strip("'")
            if value:
                os.environ["GEMINI_API_KEY"] = value
            break


def _get_client() -> genai.Client:
    """Create a Gemini client using GEMINI_API_KEY with a per-request timeout."""
    _load_dotenv_key()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add GEMINI_API_KEY=AIza... to .env or run "
            'export GEMINI_API_KEY="AIza..." in your terminal.'
        )
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=PER_REQUEST_TIMEOUT_MS),
    )


def _strip_json_fences(raw_content: str) -> str:
    """Remove optional ```json ... ``` markdown fences from model output."""
    text = (raw_content or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _generate_with_retry(
    client: genai.Client, prompt: str, system_instruction: str, temperature: float
) -> str:
    """Try models within a strict 2-minute total budget so calls never drag on."""
    deadline = time.monotonic() + MAX_TOTAL_SECONDS
    errors: list[str] = []

    for model_id in MODELS_TO_TRY:
        if deadline - time.monotonic() <= 1.0:
            break

        for attempt in range(2):
            if deadline - time.monotonic() <= 1.0:
                break
            try:
                response = client.models.generate_content(
                    model=model_id,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=temperature,
                        response_mime_type="application/json",
                    ),
                )
                return response.text or "{}"
            except Exception as exc:
                errors.append(f"{model_id}: {exc}")
                msg = str(exc)
                if ("503" in msg or "UNAVAILABLE" in msg or "429" in msg) and attempt == 0:
                    sleep_for = min(2.0, max(0.0, (deadline - time.monotonic()) - 1.0))
                    if sleep_for > 0:
                        time.sleep(sleep_for)
                    continue
                break

    if time.monotonic() >= deadline:
        raise TimeoutError(
            f"Gemini analysis reached the {int(MAX_TOTAL_SECONDS)}-second limit. "
            + ("Last error: " + errors[-1] if errors else "Try again shortly.")
        )
    if errors:
        raise RuntimeError("Gemini request failed: " + " | ".join(errors))
    raise RuntimeError("Gemini request did not return a response.")


def analyze_pdf_with_gemini(raw_text: str, filename: str) -> dict[str, Any]:
    """Read lecture PDF text and extract clean concepts & explanations."""
    client = _get_client()

    trimmed_text = (raw_text or "").strip()[:16000]
    if not trimmed_text:
        raise ValueError("No readable text was found in the PDF to analyze.")

    prompt = f"""
You are an expert university tutor. Carefully read and analyze the following lecture PDF text from "{filename}".
Ignore course/semester/week headers, dates/codes (like 2026.10 or .10.27), slide numbers, and layout symbols ("=>", "vToday's topic", bullets).

Return ONLY valid JSON matching this exact structure:
{{
  "concepts": ["Concept 1", "Concept 2", "..."],
  "concept_explanations": {{
    "Concept 1": "Clear, concise 1-2 sentence explanation in plain English of what this concept means in the lecture.",
    "Concept 2": "Clear, concise 1-2 sentence explanation in plain English of what this concept means in the lecture."
  }},
  "key_takeaways": [
    "Clean, standalone summary sentence 1 explaining an idea from the lecture.",
    "Clean, standalone summary sentence 2 explaining an idea from the lecture."
  ]
}}

Rules:
- Extract 8 to 12 genuine academic concepts or topics from the lecture.
- Every explanation in "concept_explanations" must explain what the concept actually means in plain, readable English (never paste raw slide headers or index codes).
- Every item in "key_takeaways" must be a complete, clear, standalone sentence.

Lecture PDF Text:
{trimmed_text}
""".strip()

    content = _generate_with_retry(
        client=client,
        prompt=prompt,
        system_instruction="You produce clean, accurate JSON study notes from lecture material.",
        temperature=0.2,
    )
    parsed = json.loads(_strip_json_fences(content))

    concepts = [
        str(c).strip()
        for c in (parsed.get("concepts") or [])
        if str(c).strip()
    ][:15]

    raw_exp = parsed.get("concept_explanations") or {}
    concept_explanations: dict[str, str] = {}
    if isinstance(raw_exp, dict):
        for k, v in raw_exp.items():
            key_s = str(k).strip()
            val_s = str(v).strip()
            if key_s and val_s:
                concept_explanations[key_s] = val_s

    key_takeaways = [
        str(s).strip()
        for s in (parsed.get("key_takeaways") or [])
        if len(str(s).strip()) >= 15
    ][:25]

    return {
        "concepts": concepts,
        "concept_explanations": concept_explanations,
        "sentences": key_takeaways,
        "used_gemini": True,
    }


def generate_quiz_with_gemini(
    materials: dict[str, Any], num_questions: int = 5, seed: int = 1
) -> list[dict[str, Any]]:
    """Generate multiple-choice questions and explanations from analyzed lecture material."""
    client = _get_client()

    concepts = materials.get("concepts", [])[:12]
    explanations = materials.get("concept_explanations", {})
    takeaways = (materials.get("sentences", []) or [])[:12]

    context_block = json.dumps(
        {
            "concepts": concepts,
            "concept_explanations": explanations,
            "key_takeaways": takeaways,
        },
        ensure_ascii=False,
    )

    prompt = f"""
Create {num_questions} high-quality multiple-choice study questions based on this analyzed lecture material (variation seed: {seed}).
Do NOT use semester/week banners, dates/slide codes (like .10.27 or 2026.11), or raw slide fragments.
Make sure each question tests real understanding of a concept or takeaway from the lecture, with 4 distinct answer choices (plain option text without "A. " prefixes) and a clear explanation of the concept.

Return ONLY valid JSON matching this exact structure:
{{
  "questions": [
    {{
      "concept": "Concept name",
      "question": "Clear, natural question ending with a space before question mark if appropriate, e.g. Which concept matches this point ?",
      "options": ["Option 1", "Option 2", "Option 3", "Option 4"],
      "answer": "Exact matching string from options",
      "explanation": "Clear 1-2 sentence explanation of what this concept means in the lecture."
    }}
  ]
}}

Analyzed Material:
{context_block}
""".strip()

    content = _generate_with_retry(
        client=client,
        prompt=prompt,
        system_instruction="You create clear, accurate multiple-choice exam questions and explanations in JSON.",
        temperature=0.35,
    )
    parsed = json.loads(_strip_json_fences(content))
    raw_questions = parsed.get("questions") or []

    formatted: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_questions[:num_questions], start=1):
        if not isinstance(item, dict):
            continue
        q_text = str(item.get("question") or "").strip()
        opts = [str(o).strip() for o in (item.get("options") or []) if str(o).strip()]
        ans = str(item.get("answer") or "").strip()
        exp = str(item.get("explanation") or "").strip()
        concept = str(item.get("concept") or "Lecture Concept").strip()

        if not q_text or len(opts) < 2:
            continue
        if ans not in opts:
            opts = [ans] + opts[:3] if ans else opts[:4]
            ans = opts[0]

        formatted.append(
            {
                "id": f"gem_q_{seed}_{idx}",
                "question": q_text,
                "options": opts[:4],
                "answer": ans,
                "explanation": exp or f"{concept} is an important concept from your lecture.",
                "concept": concept,
            }
        )

    return formatted
```


# FILE: modules/pdf_parser.py

```python
"""Offline PDF text and key concept extraction using pypdf."""

import io
import re
from collections import Counter
from typing import Any

from pypdf import PdfReader
from pypdf.errors import PdfReadError

# Common English stopwords filtered during word-frequency concept extraction.
STOPWORDS: set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being",
    "below", "between", "both", "but", "by", "can", "can't", "cannot", "could",
    "couldn't", "did", "didn't", "do", "does", "doesn't", "doing", "don't", "down",
    "during", "each", "few", "for", "from", "further", "had", "hadn't", "has",
    "hasn't", "have", "haven't", "having", "he", "her", "here", "hers", "herself",
    "him", "himself", "his", "how", "i", "if", "in", "into", "is", "isn't", "it",
    "it's", "its", "itself", "just", "me", "might", "more", "most", "mustn't",
    "my", "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or",
    "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same",
    "shan't", "she", "should", "shouldn't", "so", "some", "such", "than", "that",
    "that's", "the", "their", "theirs", "them", "themselves", "then", "there",
    "there's", "these", "they", "they'd", "they'll", "they're", "they've", "this",
    "those", "through", "to", "too", "under", "until", "up", "very", "was",
    "wasn't", "we", "we'd", "we'll", "we're", "we've", "were", "weren't", "what",
    "what's", "when", "where", "which", "while", "who", "whom", "why", "with",
    "won't", "would", "wouldn't", "you", "you'd", "you'll", "you're", "you've",
    "your", "yours", "yourself", "yourselves", "also", "using", "used", "use",
    "slide", "slides", "lecture", "chapter", "section", "page", "example",
}


def extract_pdf_text(file_bytes: bytes) -> tuple[str, int, str | None]:
    """Extract text from uploaded PDF bytes and return (text, page_count, error_msg)."""
    if not file_bytes:
        return "", 0, "The uploaded file is empty."

    try:
        reader = PdfReader(io.BytesIO(file_bytes))
    except (PdfReadError, Exception) as exc:
        return "", 0, f"Could not read this PDF file ({exc}). Try another valid PDF."

    page_count = len(reader.pages)
    if page_count == 0:
        return "", 0, "This PDF contains zero pages."

    extracted_pages: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        cleaned_page = re.sub(r"\s+", " ", page_text).strip()
        if cleaned_page:
            extracted_pages.append(cleaned_page)

    full_text = "\n".join(extracted_pages).strip()
    if not full_text:
        return (
            "",
            page_count,
            "No selectable text was found in this PDF. It may be a scanned image PDF; "
            "try a text-based lecture slide or syllabus PDF.",
        )

    return full_text, page_count, None


def split_into_sentences(text: str) -> list[str]:
    """Split raw text into clean, study-friendly sentences."""
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []

    # Split on sentence-ending punctuation followed by whitespace.
    raw_parts = re.split(r"(?<=[.!?])\s+", normalized)
    sentences: list[str] = []
    for part in raw_parts:
        cleaned = part.strip(" -•\t\r\n")
        # Keep sentences long enough to carry meaning, but not huge blocks.
        if 35 <= len(cleaned) <= 280 and re.search(r"[A-Za-z]", cleaned):
            sentences.append(cleaned)

    # Fallback for slide decks without periods at line ends.
    if not sentences and len(normalized) >= 30:
        chunks = [c.strip() for c in re.split(r"\s{2,}|\n+", text) if len(c.strip()) >= 30]
        sentences.extend(chunks[:20])

    return sentences


def extract_key_concepts(text: str, max_concepts: int = 15) -> list[str]:
    """Rank key concepts using word frequency after stopword filtering."""
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9_-]{2,}\b", text)
    if not words:
        return []

    filtered_counts: Counter[str] = Counter()
    display_forms: dict[str, Counter[str]] = {}

    for word in words:
        lower = word.lower()
        if lower in STOPWORDS or lower.isdigit():
            continue
        filtered_counts[lower] += 1
        display_forms.setdefault(lower, Counter())[word] += 1

    if not filtered_counts:
        return []

    top_items = filtered_counts.most_common(max_concepts)
    concepts: list[str] = []
    for lower_term, _count in top_items:
        forms = display_forms.get(lower_term)
        best_form = forms.most_common(1)[0][0] if forms else lower_term.title()
        # Title-case clean single words for neat display.
        formatted = best_form.title() if best_form.islower() else best_form
        concepts.append(formatted)

    return concepts


def score_and_select_sentences(
    sentences: list[str],
    concepts: list[str],
    max_sentences: int = 12,
) -> list[dict[str, Any]]:
    """Score sentences by how many key concepts they contain and return top items."""
    if not sentences:
        return []

    concept_lookup = {c.lower(): c for c in concepts}
    scored: list[tuple[int, int, str, list[str]]] = []

    for idx, sentence in enumerate(sentences):
        lower_sent = sentence.lower()
        matched = [
            orig for low, orig in concept_lookup.items() if re.search(rf"\b{re.escape(low)}\b", lower_sent)
        ]
        # Prefer sentences matching 1-3 concepts so definitions stay focused.
        score = len(matched) * 10
        if 1 <= len(matched) <= 3:
            score += 5
        if 55 <= len(sentence) <= 210:
            score += 3
        scored.append((score, -idx, sentence, matched))

    scored.sort(reverse=True)
    selected = scored[:max_sentences]

    results: list[dict[str, Any]] = []
    for rank, (score, _neg_idx, sentence, matched) in enumerate(selected, start=1):
        results.append(
            {
                "id": rank,
                "sentence": sentence,
                "concepts": matched,
                "score": score,
            }
        )
    return results


def process_pdf_bytes(
    file_name: str,
    file_bytes: bytes,
    max_concepts: int = 15,
    max_sentences: int = 12,
) -> tuple[dict[str, Any] | None, str | None]:
    """Run full PDF extraction and return (materials_dict, error_message)."""
    text, page_count, error = extract_pdf_text(file_bytes)
    if error:
        return None, error

    concepts = extract_key_concepts(text, max_concepts=max_concepts)
    sentences = split_into_sentences(text)
    ranked_sentences = score_and_select_sentences(
        sentences=sentences,
        concepts=concepts,
        max_sentences=max_sentences,
    )

    # Handle very short/tiny documents gracefully.
    if not concepts and not ranked_sentences:
        return (
            None,
            "This document is too short to extract study concepts or sentences. "
            "Try a lecture slide or syllabus PDF with more text.",
        )

    materials = {
        "source_name": file_name,
        "page_count": page_count,
        "extracted_chars": len(text),
        "concepts": concepts,
        "sentences": ranked_sentences,
        "preview_text": text[:1200],
    }
    return materials, None
```


# FILE: modules/planner.py

```python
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
```


# FILE: modules/quiz_engine.py

```python
"""Offline quiz generation and grading engine for StudySync."""

from __future__ import annotations

import random
import re
from typing import Any


def _extract_terms(concepts: list[Any], sentences: list[str]) -> list[str]:
    """Build a clean list of study terms from extracted concepts or text."""
    terms: list[str] = []

    for item in concepts:
        if isinstance(item, dict):
            candidate = str(item.get("term") or item.get("concept") or item.get("name") or "").strip()
        else:
            candidate = str(item).strip()
        if candidate and candidate.lower() not in {t.lower() for t in terms}:
            terms.append(candidate)

    if len(terms) < 4 and sentences:
        stopwords = {
            "the", "and", "for", "with", "that", "this", "from", "are", "was",
            "were", "been", "have", "has", "had", "into", "onto", "over", "under",
            "between", "through", "during", "before", "after", "above", "below",
            "which", "their", "there", "these", "those", "about", "using", "used",
        }
        freq: dict[str, int] = {}
        for sent in sentences:
            for word in re.findall(r"\b[A-Za-z][A-Za-z0-9_-]{3,}\b", sent):
                low = word.lower()
                if low not in stopwords:
                    freq[low] = freq.get(low, 0) + 1

        ranked = sorted(freq.items(), key=lambda pair: pair[1], reverse=True)
        for low, _ in ranked:
            formatted = low.capitalize()
            if formatted.lower() not in {t.lower() for t in terms}:
                terms.append(formatted)
            if len(terms) >= 12:
                break

    return terms


def _find_matching_sentence(term: str, sentences: list[str]) -> str:
    """Return a sentence containing the term, or a fallback study sentence."""
    pattern = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
    for sent in sentences:
        clean = " ".join(sent.split()).strip()
        if len(clean) >= 25 and pattern.search(clean):
            return clean
    for sent in sentences:
        clean = " ".join(sent.split()).strip()
        if len(clean) >= 25:
            return clean
    return f"{term} is a core topic covered in your uploaded lecture material."


def _blank_out_term(sentence: str, term: str) -> str:
    """Mask occurrences of term in a sentence for fill-in-the-blank style questions."""
    masked = re.sub(rf"\b{re.escape(term)}\b", "_____", sentence, flags=re.IGNORECASE)
    if masked == sentence:
        return f"Which concept matches this summary from your notes: \"{sentence}\"?"
    return f"Complete the note from your lecture material: \"{masked}\""


def generate_quiz(
    materials: dict[str, Any],
    num_questions: int = 5,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Generate multiple-choice questions locally from extracted PDF materials."""
    rng = random.Random(seed)
    raw_concepts = materials.get("concepts", [])
    raw_sentences = materials.get("sentences", [])

    sentences = [str(s).strip() for s in raw_sentences if isinstance(s, str) and len(s.strip()) >= 20]
    terms = _extract_terms(raw_concepts if isinstance(raw_concepts, list) else [], sentences)

    if len(terms) < 2 and not sentences:
        return []

    while len(terms) < 4:
        fallback_pool = ["Core Concept", "Key Principle", "System Process", "Exam Topic"]
        for fb in fallback_pool:
            if fb.lower() not in {t.lower() for t in terms}:
                terms.append(fb)
                break
        else:
            break

    candidate_terms = terms.copy()
    rng.shuffle(candidate_terms)
    target_count = min(max(1, num_questions), len(candidate_terms), 15)

    questions: list[dict[str, Any]] = []
    for idx in range(target_count):
        correct_term = candidate_terms[idx]
        context_sentence = _find_matching_sentence(correct_term, sentences)
        prompt = _blank_out_term(context_sentence, correct_term)

        distractors = [
            t for t in terms if t.lower() != correct_term.lower()
        ]
        rng.shuffle(distractors)
        options = [correct_term] + distractors[:3]
        rng.shuffle(options)

        questions.append(
            {
                "id": f"q_{idx + 1}",
                "question": prompt,
                "options": options,
                "answer": correct_term,
                "concept": correct_term,
                "source_sentence": context_sentence,
            }
        )

    return questions


def grade_quiz(
    questions: list[dict[str, Any]],
    user_answers: dict[str, str],
) -> dict[str, Any]:
    """Grade user answers and return score summary plus per-question breakdown."""
    total = len(questions)
    correct_count = 0
    missed_concepts: list[str] = []
    details: list[dict[str, Any]] = []

    for q in questions:
        qid = q["id"]
        correct = q["answer"]
        chosen = user_answers.get(qid, "")
        is_correct = chosen == correct
        if is_correct:
            correct_count += 1
        elif q.get("concept"):
            missed_concepts.append(str(q["concept"]))

        details.append(
            {
                "id": qid,
                "question": q["question"],
                "chosen": chosen or "(No answer)",
                "answer": correct,
                "is_correct": is_correct,
                "source_sentence": q.get("source_sentence", ""),
            }
        )

    score_pct = round((correct_count / total) * 100, 1) if total > 0 else 0.0
    return {
        "correct": correct_count,
        "total": total,
        "score_pct": score_pct,
        "missed_concepts": missed_concepts,
        "details": details,
    }
```


# FILE: modules/settings_page.py

```python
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
```


# FILE: modules/storage.py

```python
"""Storage helpers backed by SQLite per user profile."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.auth import (
    DB_PATH,
    _empty_user_state,
    load_user_state_from_db,
    save_user_state_to_db,
)

PROGRESS_FILE: Path = DB_PATH

DEFAULT_STATE_TEMPLATE: dict[str, Any] = _empty_user_state()


def load_state(username: str | None = None) -> dict[str, Any]:
    """Load progress only for the logged-in username."""
    if not username:
        return _empty_user_state()
    return load_user_state_from_db(username)


def save_state(state: dict[str, Any], username: str | None = None) -> None:
    """Save progress only for the logged-in username."""
    if not username or not isinstance(state, dict):
        return
    save_user_state_to_db(username, state)
```


# FILE: modules/styles.py

```python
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
```


# FILE: pages/__init__.py

```python
"""Page modules package for StudySync."""
```


# FILE: pages/analytics.py

```python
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
```


# FILE: pages/dashboard.py

```python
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
```


# FILE: pages/flashcards.py

```python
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
```


# FILE: pages/planner_page.py

```python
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
```


# FILE: pages/quiz.py

```python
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
```


# FILE: pages/settings_page.py

```python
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
```


# FILE: pages/upload.py

```python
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
```


# FILE: requirements.txt

```text
streamlit>=1.38.0
pypdf>=4.0.0
pandas>=2.2.0
plotly>=5.22.0
streamlit-option-menu>=0.3.13
```
