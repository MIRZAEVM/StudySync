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