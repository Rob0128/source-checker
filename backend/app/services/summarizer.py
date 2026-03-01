"""LLM-powered summarization of papers and their references."""

import os
import anthropic
from typing import List
from .source_lookup import EnrichedReference
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def summarize_paper_and_refs(text: str, refs: List[EnrichedReference]) -> dict:
    """Summarize the paper's key claims (backed by references) and each reference."""

    # Truncate paper text to fit context
    paper_text = text[:12000]

    # Build ref context
    ref_summaries_input = "\n".join(
        f"- [{r.id}] {r.title or 'Unknown'} ({r.year or '?'}) — {r.abstract[:200] if r.abstract else 'No abstract'}"
        for r in refs[:50]
    )

    prompt = f"""Analyze this research paper and its references.

PAPER TEXT (may be truncated):
{paper_text}

REFERENCES WITH ABSTRACTS:
{ref_summaries_input}

Please provide:

1. **PAPER SUMMARY**: The main findings/claims of this paper. For EACH key claim, note which reference(s) [by ID] support it. Only include claims that are backed by references.

2. **REFERENCE SUMMARIES**: For each reference listed above, provide a 1-2 sentence summary of what that reference is about (based on its title and abstract). If no abstract is available, summarize based on the title.

3. **COUNTER-EVIDENCE CONCERNS**: Note any claims where the supporting references seem weak, outdated, or potentially contradicted. Flag any logical gaps.

Format your response as:

## Paper Summary
- [Claim 1] supported by [ref IDs] 
- [Claim 2] supported by [ref IDs]
...

## Reference Summaries
- [1] Summary of what this reference covers
- [2] Summary...
...

## Concerns
- Any issues, gaps, or concerns about the evidence base
"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
    )

    return {
        "paper_summary": response.content[0].text,
    }


def search_counter_articles(refs: List[EnrichedReference]) -> List[dict]:
    """Find potentially contradicting articles for key references."""
    # We'll use Semantic Scholar's recommendations endpoint
    # This is a placeholder — can be expanded
    counter_articles = []
    # TODO: implement via Semantic Scholar search for contradicting terms
    return counter_articles
