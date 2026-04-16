from __future__ import annotations

import io
from typing import Any, Generator, cast

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, desc
from sqlalchemy.orm import Session, sessionmaker

from app.matcher import ResumeMatcher
from app.models import Base, JobDescriptionRecord, MatchResult, ResumeRecord
from app.parser import extract_text_from_pdf, parse_job_description, parse_resume_text

DATABASE_URL = "sqlite:///./resume_matcher.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Resume Matching System", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

matcher = ResumeMatcher()


class JobDescriptionInput(BaseModel):
    jd_text: str


def _as_dict(value: Any) -> dict[str, Any]:
    return cast(dict[str, Any], value) if isinstance(value, dict) else {}


def _as_str_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    return []


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/upload-resumes")
async def upload_resumes(files: list[UploadFile] = File(...), db: Session = Depends(get_db)) -> dict:
    if not files:
        raise HTTPException(status_code=400, detail="Please upload at least one PDF resume.")

    saved = []
    for file in files:
        filename = file.filename or ""
        if not filename.lower().endswith(".pdf"):
            continue

        file_bytes = await file.read()
        text = extract_text_from_pdf(file_bytes)
        if not text.strip():
            continue

        parsed = parse_resume_text(text)
        record = ResumeRecord(file_name=filename, raw_text=text, parsed_data=parsed)
        db.add(record)
        db.flush()
        saved.append({"id": record.id, "file_name": record.file_name, "name": parsed.get("name")})

    db.commit()
    return {"uploaded_count": len(saved), "resumes": saved}


@app.post("/analyze-jd")
def analyze_jd(payload: JobDescriptionInput, db: Session = Depends(get_db)) -> dict:
    if not payload.jd_text.strip():
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")

    parsed_jd = parse_job_description(payload.jd_text)
    jd_record = JobDescriptionRecord(
        role_title=parsed_jd.get("role_title"),
        jd_text=payload.jd_text,
        parsed_data=parsed_jd,
    )
    db.add(jd_record)
    db.commit()
    db.refresh(jd_record)
    return {"job_description_id": jd_record.id, "parsed_jd": parsed_jd}


@app.post("/match")
def run_matching(job_description_id: int, db: Session = Depends(get_db)) -> dict:
    jd_record = db.query(JobDescriptionRecord).filter(JobDescriptionRecord.id == job_description_id).first()
    if not jd_record:
        raise HTTPException(status_code=404, detail="Job description not found.")

    resumes = db.query(ResumeRecord).all()
    if not resumes:
        raise HTTPException(status_code=400, detail="No resumes available. Upload resumes first.")

    db.query(MatchResult).filter(MatchResult.job_description_id == job_description_id).delete()
    db.flush()

    results = []
    for resume in resumes:
        jd_text = cast(str, jd_record.jd_text)
        jd_parsed = _as_dict(jd_record.parsed_data)
        resume_text = cast(str, resume.raw_text)
        resume_parsed = _as_dict(resume.parsed_data)
        match = matcher.match(jd_text, jd_parsed, resume_text, resume_parsed)
        result = MatchResult(
            resume_id=resume.id,
            job_description_id=job_description_id,
            score=match["score"],
            matching_skills=match["matching_skills"],
            missing_skills=match["missing_skills"],
            explanation=match["explanation"],
        )
        db.add(result)
        db.flush()
        results.append(
            {
                "result_id": result.id,
                "resume_id": resume.id,
                "candidate_name": resume.parsed_data.get("name"),
                "score": result.score,
                "matching_skills": result.matching_skills,
                "missing_skills": result.missing_skills,
                "explanation": result.explanation,
            }
        )

    db.commit()
    ranked = sorted(results, key=lambda row: row["score"], reverse=True)
    return {"job_description_id": job_description_id, "results": ranked}


@app.get("/results")
def get_results(job_description_id: int | None = None, top_n: int | None = None, db: Session = Depends(get_db)) -> dict:
    query = db.query(MatchResult).join(ResumeRecord).join(JobDescriptionRecord).order_by(desc(MatchResult.score))
    if job_description_id:
        query = query.filter(MatchResult.job_description_id == job_description_id)

    rows = query.all()
    payload = []
    for row in rows:
        payload.append(
            {
                "result_id": row.id,
                "resume_id": row.resume.id,
                "candidate_name": row.resume.parsed_data.get("name"),
                "email": row.resume.parsed_data.get("email"),
                "phone": row.resume.parsed_data.get("phone"),
                "score": row.score,
                "matching_skills": row.matching_skills,
                "missing_skills": row.missing_skills,
                "explanation": row.explanation,
                "parsed_resume": row.resume.parsed_data,
            }
        )

    if top_n:
        payload = payload[:top_n]
    return {"count": len(payload), "results": payload}


@app.get("/results/{resume_id}")
def get_candidate_detail(resume_id: int, db: Session = Depends(get_db)) -> dict:
    resume = db.query(ResumeRecord).filter(ResumeRecord.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return {"resume_id": resume.id, "file_name": resume.file_name, "parsed_data": resume.parsed_data}


@app.get("/results-csv")
def download_results_csv(job_description_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(MatchResult).join(ResumeRecord).order_by(desc(MatchResult.score))
    if job_description_id:
        query = query.filter(MatchResult.job_description_id == job_description_id)
    rows = query.all()

    stream = io.StringIO()
    stream.write("candidate_name,email,score,matching_skills,missing_skills,explanation\n")
    for row in rows:
        parsed = _as_dict(row.resume.parsed_data)
        matching_skills = ", ".join(_as_str_list(row.matching_skills))
        missing_skills = ", ".join(_as_str_list(row.missing_skills))
        explanation = (row.explanation or "").replace('"', '""')
        candidate_name = str(parsed.get("name", "")).replace('"', '""')
        email = str(parsed.get("email", "")).replace('"', '""')
        score = row.score
        stream.write(
            f'"{candidate_name}","{email}",{score},"{matching_skills}","{missing_skills}","{explanation}"\n'
        )
    stream.seek(0)
    return StreamingResponse(
        iter([stream.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=ranked_candidates.csv"},
    )
