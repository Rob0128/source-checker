# 🔍 Source Checker

Analyze the credibility of any research paper's sources. Upload a PDF or paste a URL — get an instant credibility report.

## Features

- **PDF upload or URL** — supports arXiv, DOI links, direct PDFs
- **Reference extraction** — automatically pulls all citations from the bibliography
- **Source enrichment** — looks up each reference via Semantic Scholar (citations, journal, abstract)
- **Credibility scoring** — per-reference and overall paper score (0-100)
- **AI analysis** — LLM-powered summary of key claims, reference summaries, and evidence gaps
- **Flags** — retracted sources, old references, zero-citation papers

## Tech Stack

- **Backend**: Python, FastAPI, PyMuPDF, Semantic Scholar API, Anthropic Claude
- **Frontend**: React (Vite)

## Setup

### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn pymupdf httpx beautifulsoup4 pydantic python-multipart anthropic python-dotenv
cp .env.example .env  # add your ANTHROPIC_API_KEY
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Roadmap

- [ ] Counter-article search
- [ ] Batch processing
- [ ] Export reports (PDF/JSON)
- [ ] Browser extension
- [ ] Journal impact factor integration
