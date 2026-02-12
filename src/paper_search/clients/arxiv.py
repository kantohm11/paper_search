"""arXiv API client.

API docs: https://info.arxiv.org/help/api/
Rate limit: 1 request per 3 seconds.
"""

from __future__ import annotations

import asyncio
import time
import xml.etree.ElementTree as ET

import httpx

from paper_search.models import PaperResult

BASE_URL = "https://export.arxiv.org/api/query"
ATOM_NS = "http://www.w3.org/2005/Atom"
ARXIV_NS = "http://arxiv.org/schemas/atom"

# Rate limiter: 1 request per 3 seconds
_last_request_time: float = 0.0


async def _rate_limit() -> None:
    global _last_request_time
    now = time.monotonic()
    elapsed = now - _last_request_time
    if elapsed < 3.0 and _last_request_time > 0:
        await asyncio.sleep(3.0 - elapsed)
    _last_request_time = time.monotonic()


def _text(element: ET.Element | None) -> str:
    if element is None:
        return ""
    return (element.text or "").strip()


def _parse_entry(entry: ET.Element) -> PaperResult:
    """Parse an Atom entry into a PaperResult."""
    title = _text(entry.find(f"{{{ATOM_NS}}}title"))
    # Normalize whitespace in title
    title = " ".join(title.split())

    # Authors
    authors = []
    for author_el in entry.findall(f"{{{ATOM_NS}}}author"):
        name = _text(author_el.find(f"{{{ATOM_NS}}}name"))
        if name:
            authors.append(name)

    # Abstract
    abstract = _text(entry.find(f"{{{ATOM_NS}}}summary"))
    abstract = " ".join(abstract.split())

    # arXiv ID — extract from the entry id URL
    entry_id = _text(entry.find(f"{{{ATOM_NS}}}id"))
    # Format: http://arxiv.org/abs/2401.12345v1
    arxiv_id = ""
    if "/abs/" in entry_id:
        arxiv_id = entry_id.split("/abs/")[-1]
        # Strip version suffix
        if arxiv_id and arxiv_id[-1].isdigit() and "v" in arxiv_id:
            arxiv_id = arxiv_id.rsplit("v", 1)[0]

    # DOI
    doi_el = entry.find(f"{{{ARXIV_NS}}}doi")
    doi = _text(doi_el) if doi_el is not None else None

    # Published date
    published = _text(entry.find(f"{{{ATOM_NS}}}published"))
    year = int(published[:4]) if published and len(published) >= 4 else None

    # Categories
    categories = []
    for cat_el in entry.findall(f"{{{ATOM_NS}}}category"):
        term = cat_el.get("term", "")
        if term:
            categories.append(term)

    # Primary category
    primary_cat = entry.find(f"{{{ARXIV_NS}}}primary_category")
    if primary_cat is not None:
        pc = primary_cat.get("term", "")
        if pc and pc not in categories:
            categories.insert(0, pc)

    # Journal ref
    journal_ref = _text(entry.find(f"{{{ARXIV_NS}}}journal_ref"))

    url = f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else ""

    return PaperResult(
        title=title,
        authors=authors,
        abstract=abstract,
        arxiv_id=arxiv_id or None,
        doi=doi,
        year=year,
        source="arxiv",
        url=url,
        categories=categories,
        journal=journal_ref or None,
    )


async def search(
    query: str,
    max_results: int = 10,
    sort: str = "submittedDate",
) -> list[PaperResult]:
    """Search arXiv for papers.

    Args:
        query: arXiv search query.
        max_results: Maximum number of results (1-50).
        sort: Sort by — "submittedDate", "relevance", or "lastUpdatedDate".
    """
    await _rate_limit()

    sort_by = {
        "submittedDate": "submittedDate",
        "mostrecent": "submittedDate",
        "relevance": "relevance",
        "lastUpdatedDate": "lastUpdatedDate",
    }.get(sort, "submittedDate")

    params = {
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": min(max_results, 50),
        "sortBy": sort_by,
        "sortOrder": "descending",
    }

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(BASE_URL, params=params)
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    entries = root.findall(f"{{{ATOM_NS}}}entry")

    results = []
    for entry in entries:
        # Skip error entries (arXiv returns an entry with "Error" id for bad queries)
        entry_id = _text(entry.find(f"{{{ATOM_NS}}}id"))
        if "api/errors" in entry_id:
            continue
        results.append(_parse_entry(entry))

    return results


async def get_paper(arxiv_id: str) -> PaperResult | None:
    """Fetch a single paper by arXiv ID.

    Args:
        arxiv_id: arXiv identifier (e.g., "2401.12345" or "hep-th/9905111").
    """
    await _rate_limit()

    params = {"id_list": arxiv_id, "max_results": 1}

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(BASE_URL, params=params)
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    entries = root.findall(f"{{{ATOM_NS}}}entry")

    if not entries:
        return None

    entry = entries[0]
    # Check if this is an error/empty result
    title = _text(entry.find(f"{{{ATOM_NS}}}title"))
    if title == "Error":
        return None

    return _parse_entry(entry)
