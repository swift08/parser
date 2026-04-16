# AI Resume Matching System

Production-ready MVP for ATS-style resume screening:

- Upload multiple resume PDFs
- Parse structured candidate metadata
- Analyze a Job Description
- Rank candidates by semantic relevance
- View results dashboard and candidate details
- Export ranked results as CSV

## Tech Stack

- **Backend:** FastAPI, SQLAlchemy, SQLite, pdfplumber, PyMuPDF, spaCy, scikit-learn, Sentence Transformers
- **Frontend:** React (Vite), Axios, React Router, React Dropzone

## Project Structure

```text
backend/
  app/
    main.py
    parser.py
    matcher.py
    models.py
frontend/
  src/
    components/
    pages/
    services/api.js
README.md
```

## Backend Setup

1. Open terminal in `backend`
2. Create and activate virtual environment
3. Install dependencies
4. Start FastAPI

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API base URL: `http://127.0.0.1:8000`

### Key API Endpoints

- `POST /upload-resumes` - multipart upload for multiple PDF resumes
- `POST /analyze-jd` - parse JD text
- `POST /match?job_description_id=<id>` - run ranking
- `GET /results` - fetch ranked candidates
- `GET /results/{resume_id}` - candidate parsed details
- `GET /results-csv` - download ranking as CSV

## Frontend Setup

1. Open terminal in `frontend`
2. Install dependencies
3. Start dev server

```bash
cd frontend
npm install
npm run dev
```

Frontend URL: shown by Vite (typically `http://127.0.0.1:5173`)

## Matching Logic

Each candidate score (0-100) is computed with weighted hybrid matching:

- Semantic similarity (Sentence Transformers, fallback to TF-IDF): **60%**
- Required skill overlap: **30%**
- Experience fit: **10%**

Output includes:

- Score percentage
- Matching skills
- Missing skills
- Brief explanation of scoring factors

## Notes

- If `sentence-transformers` model cannot load, system automatically falls back to TF-IDF.
- spaCy model loading is resilient; extraction still works with fallback tokenization.
- Data is stored in `backend/resume_matcher.db` (SQLite).
