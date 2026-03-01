"""PDF and URL ingestion — extract raw text from papers."""

import io
import re
import fitz  # PyMuPDF
import httpx
from bs4 import BeautifulSoup


def ingest_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extract text from PDF bytes."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = []
    for page in doc:
        pages.append(page.get_text())
    return "\n".join(pages)


async def ingest_from_url(url: str) -> str:
    """Download a paper from URL and extract text.
    
    Handles:
    - Direct PDF links
    - arXiv abstract pages (converts to PDF URL)
    - PubMed/DOI pages (tries to find PDF link)
    """
    url = _normalize_url(url)

    async with httpx.AsyncClient(follow_redirects=True, timeout=30) as client:
        resp = await client.get(url, headers={"User-Agent": "SourceChecker/0.1"})
        resp.raise_for_status()

        content_type = resp.headers.get("content-type", "")

        if "pdf" in content_type or url.endswith(".pdf"):
            return ingest_pdf_bytes(resp.content)

        # HTML page — try to find a PDF link
        soup = BeautifulSoup(resp.text, "html.parser")

        # Look for PDF meta tag or link
        pdf_url = None
        meta = soup.find("meta", {"name": "citation_pdf_url"})
        if meta and meta.get("content"):
            pdf_url = meta["content"]

        if not pdf_url:
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if href.endswith(".pdf"):
                    pdf_url = href if href.startswith("http") else f"{_base_url(url)}{href}"
                    break

        if pdf_url:
            pdf_resp = await client.get(pdf_url, headers={"User-Agent": "SourceChecker/0.1"})
            if pdf_resp.status_code == 200:
                return ingest_pdf_bytes(pdf_resp.content)

        # Fallback: just extract text from the HTML
        for tag in soup(["script", "style", "nav", "header", "footer"]):
            tag.decompose()
        return soup.get_text(separator="\n", strip=True)


def _normalize_url(url: str) -> str:
    """Convert common paper URLs to their PDF equivalents."""
    # arXiv: /abs/XXXX -> /pdf/XXXX.pdf
    arxiv_match = re.match(r"https?://arxiv\.org/abs/(.+)", url)
    if arxiv_match:
        return f"https://arxiv.org/pdf/{arxiv_match.group(1)}.pdf"

    # DOI redirect
    if url.startswith("https://doi.org/") or url.startswith("http://doi.org/"):
        return url  # httpx will follow redirects

    return url


def _base_url(url: str) -> str:
    from urllib.parse import urlparse
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"
