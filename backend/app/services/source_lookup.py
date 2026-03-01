"""Enrich references with metadata from Semantic Scholar and CrossRef."""

import httpx
from typing import List
from pydantic import BaseModel
from .reference_parser import RawReference


class EnrichedReference(BaseModel):
    id: str
    raw_text: str
    authors: str = ""
    title: str = ""
    year: int | None = None
    journal: str = ""
    citation_count: int | None = None
    influential_citation_count: int | None = None
    is_open_access: bool = False
    abstract: str = ""
    doi: str = ""
    url: str = ""
    retracted: bool = False
    source_avg_year: float | None = None  # avg year of THIS ref's own references
    credibility_score: float | None = None


async def enrich_references(refs: List[RawReference]) -> List[EnrichedReference]:
    """Look up each reference in Semantic Scholar."""
    enriched = []
    async with httpx.AsyncClient(timeout=15) as client:
        for ref in refs:
            er = await _lookup_single(client, ref)
            enriched.append(er)
    return enriched


async def _lookup_single(client: httpx.AsyncClient, ref: RawReference) -> EnrichedReference:
    """Try to find a reference in Semantic Scholar."""
    base = EnrichedReference(
        id=ref.id,
        raw_text=ref.raw_text,
        authors=ref.authors,
        title=ref.title,
        year=ref.year,
        journal=ref.journal,
    )

    if not ref.title and not ref.authors:
        return base

    try:
        # Search by title
        query = ref.title or ref.raw_text[:100]
        resp = await client.get(
            "https://api.semanticscholar.org/graph/v1/paper/search",
            params={
                "query": query,
                "limit": 1,
                "fields": "title,year,citationCount,influentialCitationCount,isOpenAccess,abstract,externalIds,journal,references",
            },
        )

        if resp.status_code != 200:
            return base

        data = resp.json()
        if not data.get("data"):
            return base

        paper = data["data"][0]

        base.title = paper.get("title", base.title)
        base.year = paper.get("year", base.year)
        base.citation_count = paper.get("citationCount")
        base.influential_citation_count = paper.get("influentialCitationCount")
        base.is_open_access = paper.get("isOpenAccess", False)
        base.abstract = (paper.get("abstract") or "")[:500]

        if paper.get("journal"):
            base.journal = paper["journal"].get("name", "")

        ext_ids = paper.get("externalIds") or {}
        if ext_ids.get("DOI"):
            base.doi = ext_ids["DOI"]
            base.url = f"https://doi.org/{ext_ids['DOI']}"

        # Calculate avg year of this paper's own references
        refs_list = paper.get("references") or []
        ref_years = [r.get("year") for r in refs_list if r.get("year")]
        if ref_years:
            base.source_avg_year = round(sum(ref_years) / len(ref_years), 1)

        # Calculate individual credibility
        base.credibility_score = _calc_credibility(base)

    except Exception:
        pass

    return base


def _calc_credibility(ref: EnrichedReference) -> float:
    """Score an individual reference 0-100."""
    score = 50.0  # baseline

    # Citation count (max +25)
    if ref.citation_count is not None:
        if ref.citation_count >= 100:
            score += 25
        elif ref.citation_count >= 20:
            score += 15
        elif ref.citation_count >= 5:
            score += 8
        elif ref.citation_count == 0:
            score -= 5

    # Influential citations (max +10)
    if ref.influential_citation_count and ref.influential_citation_count >= 5:
        score += 10
    elif ref.influential_citation_count and ref.influential_citation_count >= 1:
        score += 5

    # Has a journal (credibility signal)
    if ref.journal:
        score += 5

    # Open access bonus (transparency)
    if ref.is_open_access:
        score += 3

    # Recency (slight bonus for <10 years old if year known)
    if ref.year and ref.year >= 2016:
        score += 5
    elif ref.year and ref.year < 2000:
        score -= 3

    # Retraction is devastating
    if ref.retracted:
        score -= 40

    return min(max(score, 0), 100)
