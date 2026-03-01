from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from .services.ingestion import ingest_pdf_bytes, ingest_from_url
from .services.reference_parser import extract_references
from .services.source_lookup import enrich_references
from .services.scoring import score_paper
from .services.summarizer import summarize_paper_and_refs

app = FastAPI(title="Source Checker", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/analyze")
async def analyze_paper(
    file: Optional[UploadFile] = File(None),
    url: Optional[str] = Form(None),
):
    if not file and not url:
        return {"error": "Provide a PDF file or a URL"}

    # Step 1: Get raw text
    if file:
        pdf_bytes = await file.read()
        text = ingest_pdf_bytes(pdf_bytes)
    else:
        text = await ingest_from_url(url)

    if not text:
        return {"error": "Could not extract text from the provided source"}

    # Step 2: Extract references
    references = extract_references(text)

    # Step 3: Enrich with metadata from APIs
    enriched = await enrich_references(references)

    # Step 4: Score everything
    result = score_paper(text, enriched)

    # Step 5: LLM summarization
    try:
        summary = summarize_paper_and_refs(text, enriched)
        result["ai_analysis"] = summary["paper_summary"]
    except Exception as e:
        result["ai_analysis"] = f"Summarization unavailable: {str(e)}"

    return result


@app.get("/api/health")
async def health():
    return {"status": "ok"}
