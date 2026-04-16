from __future__ import annotations

from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from sentence_transformers import SentenceTransformer
except Exception:  # pragma: no cover
    SentenceTransformer = None


class ResumeMatcher:
    def __init__(self) -> None:
        self.embedding_model = None
        if SentenceTransformer is not None:
            try:
                self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
            except Exception:
                self.embedding_model = None

    def _semantic_similarity(self, jd_text: str, resume_text: str) -> float:
        if self.embedding_model:
            embeddings = self.embedding_model.encode([jd_text, resume_text])
            score = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
            return float(score)

        # Fallback to TF-IDF when transformer model is unavailable.
        vectorizer = TfidfVectorizer(stop_words="english")
        vectors = vectorizer.fit_transform([jd_text, resume_text])
        score = cosine_similarity(vectors[0:1], vectors[1:2])[0][0]
        return float(score)

    @staticmethod
    def _jaccard_skill_overlap(required_skills: set[str], resume_skills: set[str]) -> float:
        if not required_skills:
            return 0.0
        intersection = required_skills.intersection(resume_skills)
        return len(intersection) / len(required_skills)

    def match(
        self,
        jd_text: str,
        jd_parsed: dict[str, Any],
        resume_text: str,
        resume_parsed: dict[str, Any],
    ) -> dict[str, Any]:
        semantic = self._semantic_similarity(jd_text, resume_text)
        required_skills = set(skill.lower() for skill in jd_parsed.get("required_skills", []))
        resume_skills = set(skill.lower() for skill in resume_parsed.get("skills", []))
        skill_overlap = self._jaccard_skill_overlap(required_skills, resume_skills)

        required_exp = float(jd_parsed.get("experience_level_years", 0) or 0)
        candidate_exp = float(resume_parsed.get("experience_years", 0) or 0)
        exp_factor = 1.0 if required_exp == 0 else min(candidate_exp / required_exp, 1.0)

        weighted_score = (semantic * 0.6) + (skill_overlap * 0.3) + (exp_factor * 0.1)
        score = round(max(0.0, min(1.0, weighted_score)) * 100, 2)

        matching_skills = sorted(required_skills.intersection(resume_skills))
        missing_skills = sorted(required_skills.difference(resume_skills))

        explanation = (
            f"Semantic alignment: {semantic:.2f}, "
            f"skill overlap: {skill_overlap:.2f}, "
            f"experience fit: {exp_factor:.2f}"
        )

        return {
            "score": score,
            "matching_skills": matching_skills,
            "missing_skills": missing_skills,
            "explanation": explanation,
        }
