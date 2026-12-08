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