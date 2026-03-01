"""Extract references/citations from paper text."""

import re
from typing import List
from pydantic import BaseModel


class RawReference(BaseModel):
    id: str  # e.g. "[1]" or "1."
    raw_text: str  # the full reference string
    authors: str = ""
    title: str = ""
    year: int | None = None
    journal: str = ""


def extract_references(text: str) -> List[RawReference]:
    """Extract the references section and parse individual refs."""
    refs_section = _find_references_section(text)
    if not refs_section:
        return []

    raw_refs = _split_references(refs_section)
    parsed = []
    for ref_id, ref_text in raw_refs:
        parsed.append(_parse_single_reference(ref_id, ref_text))

    return parsed


def _find_references_section(text: str) -> str:
    """Find the references/bibliography section."""
    patterns = [
        r"(?i)\n\s*references\s*\n",
        r"(?i)\n\s*bibliography\s*\n",
        r"(?i)\n\s*works cited\s*\n",
        r"(?i)\n\s*literature cited\s*\n",
    ]
    best_pos = -1
    for pat in patterns:
        m = re.search(pat, text)
        if m and m.start() > best_pos:
            best_pos = m.end()

    if best_pos == -1:
        return ""

    return text[best_pos:]


def _split_references(section: str) -> List[tuple]:
    """Split reference section into individual references."""
    # Try numbered references: [1], [2], etc.
    numbered = re.split(r"\n\s*\[(\d+)\]\s*", section)
    if len(numbered) > 2:
        refs = []
        for i in range(1, len(numbered) - 1, 2):
            ref_id = numbered[i]
            ref_text = numbered[i + 1].strip()
            if ref_text:
                refs.append((f"[{ref_id}]", ref_text))
        if refs:
            return refs

    # Try "1." style
    dotted = re.split(r"\n\s*(\d+)\.\s+", section)
    if len(dotted) > 2:
        refs = []
        for i in range(1, len(dotted) - 1, 2):
            ref_id = dotted[i]
            ref_text = dotted[i + 1].strip()
            if ref_text:
                refs.append((f"{ref_id}.", ref_text))
        if refs:
            return refs

    # Fallback: split by double newlines
    chunks = [c.strip() for c in section.split("\n\n") if c.strip()]
    return [(str(i + 1), c) for i, c in enumerate(chunks[:100])]


def _parse_single_reference(ref_id: str, text: str) -> RawReference:
    """Parse a single reference string into structured data."""
    # Extract year
    year_match = re.search(r"\b(19|20)\d{2}\b", text)
    year = int(year_match.group()) if year_match else None

    # Try to extract title (usually in quotes or after authors/year)
    title = ""
    title_match = re.search(r'["\u201c](.+?)["\u201d]', text)
    if title_match:
        title = title_match.group(1)
    else:
        # Try: after "." following authors, before next "."
        parts = text.split(".")
        if len(parts) >= 2:
            title = parts[1].strip()

    # Authors: usually everything before the year or first period
    authors = ""
    if year_match:
        authors = text[:year_match.start()].strip().rstrip(",(")
    elif "." in text:
        authors = text.split(".")[0].strip()

    return RawReference(
        id=ref_id,
        raw_text=text[:500],
        authors=authors[:200],
        title=title[:300],
        year=year,
    )
