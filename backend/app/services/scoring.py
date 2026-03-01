"""Overall paper scoring based on all reference analysis."""

from typing import List
from .source_lookup import EnrichedReference


def score_paper(text: str, refs: List[EnrichedReference]) -> dict:
    """Generate the full analysis result with overall score."""

    if not refs:
        return {
            "overall_score": 0,
            "summary": "No references could be extracted from this paper.",
            "references": [],
            "stats": {},
        }

    # Gather stats
    years = [r.year for r in refs if r.year]
    citations = [r.citation_count for r in refs if r.citation_count is not None]
    cred_scores = [r.credibility_score for r in refs if r.credibility_score is not None]

    avg_year = round(sum(years) / len(years), 1) if years else None
    avg_citations = round(sum(citations) / len(citations), 1) if citations else None
    avg_credibility = round(sum(cred_scores) / len(cred_scores), 1) if cred_scores else None

    # Overall score components (each 0-100, weighted)
    components = {}

    # 1. Reference credibility (40%)
    if avg_credibility is not None:
        components["ref_credibility"] = avg_credibility
    else:
        components["ref_credibility"] = 30  # unknown = low confidence

    # 2. Source recency (20%) — how current are the sources?
    if avg_year:
        age = 2026 - avg_year
        if age <= 3:
            components["recency"] = 90
        elif age <= 5:
            components["recency"] = 75
        elif age <= 10:
            components["recency"] = 60
        elif age <= 20:
            components["recency"] = 40
        else:
            components["recency"] = 25
    else:
        components["recency"] = 30

    # 3. Reference count (15%) — enough sources?
    ref_count = len(refs)
    if ref_count >= 30:
        components["ref_count"] = 90
    elif ref_count >= 15:
        components["ref_count"] = 75
    elif ref_count >= 5:
        components["ref_count"] = 55
    else:
        components["ref_count"] = 30

    # 4. Source diversity — how many different journals? (15%)
    journals = set(r.journal for r in refs if r.journal)
    journal_ratio = len(journals) / len(refs) if refs else 0
    components["diversity"] = min(round(journal_ratio * 120), 100)

    # 5. Lookup success rate (10%) — could we verify the refs?
    verified = sum(1 for r in refs if r.citation_count is not None)
    verify_rate = verified / len(refs) if refs else 0
    components["verifiability"] = round(verify_rate * 100)

    # Weighted overall
    overall = round(
        components["ref_credibility"] * 0.40
        + components["recency"] * 0.20
        + components["ref_count"] * 0.15
        + components["diversity"] * 0.15
        + components["verifiability"] * 0.10
    )

    # Flag any issues
    flags = []
    retracted = [r for r in refs if r.retracted]
    if retracted:
        flags.append(f"⚠️ {len(retracted)} retracted source(s) found!")
    
    old_refs = [r for r in refs if r.year and r.year < 2000]
    if len(old_refs) > len(refs) * 0.5:
        flags.append("⚠️ Over half the sources are pre-2000")

    uncited = [r for r in refs if r.citation_count is not None and r.citation_count == 0]
    if len(uncited) > len(refs) * 0.3:
        flags.append(f"⚠️ {len(uncited)} sources have zero citations")

    return {
        "overall_score": overall,
        "score_components": components,
        "flags": flags,
        "stats": {
            "total_references": ref_count,
            "avg_year": avg_year,
            "avg_citations": avg_citations,
            "avg_credibility": avg_credibility,
            "journals_found": len(journals),
            "verified_count": verified,
        },
        "references": [r.model_dump() for r in refs],
    }
