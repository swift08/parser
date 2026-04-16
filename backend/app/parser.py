import io
import re
from collections import Counter
from typing import Any

import fitz
import pdfplumber

try:
    import spacy
except Exception:  # pragma: no cover
    spacy = None


COMMON_SKILLS = {
    "python",
    "java",
    "javascript",
    "typescript",
    "react",
    "node.js",
    "node",
    "fastapi",
    "django",
    "flask",
    "sql",
    "mongodb",
    "postgresql",
    "aws",
    "azure",
    "docker",
    "kubernetes",
    "git",
    "html",
    "css",
    "machine learning",
    "deep learning",
    "nlp",
    "tensorflow",
    "pytorch",
    "pandas",
    "numpy",
    "scikit-learn",
    "power bi",
    "tableau",
    "rest",
    "graphql",
}


def _get_spacy_nlp():
    if spacy is None:
        return None
    for model_name in ("en_core_web_sm",):
        try:
            return spacy.load(model_name)
        except Exception:
            continue
    return spacy.blank("en")


NLP = _get_spacy_nlp()


def extract_text_from_pdf(file_bytes: bytes) -> str:
    text_parts = []
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text_parts.append(page_text)
    except Exception:
        text_parts = []

    if text_parts:
        return "\n".join(text_parts).strip()

    # Fallback path for scanned/unusual PDFs.
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        for page in doc:
            text_parts.append(page.get_text("text"))
        doc.close()
    except Exception:
        return ""

    return "\n".join(part for part in text_parts if part).strip()


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _extract_name(lines: list[str]) -> str:
    for line in lines[:8]:
        clean_line = line.strip()
        if 2 <= len(clean_line.split()) <= 4 and not re.search(r"[@\d]", clean_line):
            return clean_line.title()
    return "Unknown"


def _extract_email(text: str) -> str | None:
    match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return match.group(0) if match else None


def _extract_phone(text: str) -> str | None:
    match = re.search(r"(\+?\d[\d\s().-]{8,}\d)", text)
    return match.group(1).strip() if match else None


def _extract_years_experience(text: str) -> float:
    year_matches = re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years|yrs)", text.lower())
    if not year_matches:
        return 0.0
    return max(float(value) for value in year_matches)


def _extract_section_items(text: str, section_keywords: list[str]) -> list[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    collected = []
    capture = False
    for line in lines:
        lower_line = line.lower()
        if any(keyword in lower_line for keyword in section_keywords):
            capture = True
            continue
        if capture and re.match(r"^[A-Z][A-Za-z\s]{2,20}:?$", line):
            break
        if capture:
            collected.append(line)
    return collected[:12]


def _extract_skills(text: str) -> list[str]:
    lowered = text.lower()
    found = {skill for skill in COMMON_SKILLS if skill in lowered}

    if NLP and NLP.pipe_names:
        doc = NLP(text[:10000])
        token_counts = Counter(token.text.lower() for token in doc if token.is_alpha)
        noun_phrases = [chunk.text.lower().strip() for chunk in getattr(doc, "noun_chunks", [])]
        for phrase in noun_phrases:
            if phrase in COMMON_SKILLS:
                found.add(phrase)
        for token, count in token_counts.items():
            if count > 1 and token in COMMON_SKILLS:
                found.add(token)

    return sorted(found)


def _extract_keywords(text: str, limit: int = 25) -> list[str]:
    if NLP and NLP.pipe_names:
        doc = NLP(text[:12000])
        words = [
            token.lemma_.lower()
            for token in doc
            if token.is_alpha and not token.is_stop and len(token.text) > 2
        ]
    else:
        words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())

    counts = Counter(words)
    return [word for word, _ in counts.most_common(limit)]


def parse_resume_text(text: str) -> dict[str, Any]:
    raw_lines = [line for line in text.splitlines() if line.strip()]
    normalized = _normalize_text(text)
    skills = _extract_skills(text)
    experience = _extract_section_items(text, ["experience", "employment", "work history"])
    education = _extract_section_items(text, ["education", "academic", "qualification"])
    projects = _extract_section_items(text, ["projects", "project experience"])

    return {
        "name": _extract_name(raw_lines),
        "email": _extract_email(normalized),
        "phone": _extract_phone(normalized),
        "skills": skills,
        "experience_years": _extract_years_experience(normalized),
        "experience_roles": experience,
        "education": education,
        "projects": projects,
        "keywords": _extract_keywords(text),
    }


def parse_job_description(jd_text: str) -> dict[str, Any]:
    normalized = _normalize_text(jd_text)
    skills = _extract_skills(jd_text)
    keywords = _extract_keywords(jd_text)

    role_title = None
    role_match = re.search(
        r"(?:role|position|job title)\s*[:\-]\s*([A-Za-z0-9\s/+-]{3,60})",
        jd_text,
        flags=re.IGNORECASE,
    )
    if role_match:
        role_title = role_match.group(1).strip()

    if not role_title:
        top_line = next((line.strip() for line in jd_text.splitlines() if line.strip()), "")
        role_title = top_line[:80] if top_line else "Unspecified Role"

    return {
        "role_title": role_title,
        "required_skills": skills,
        "experience_level_years": _extract_years_experience(normalized),
        "keywords": keywords,
    }
