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