"""INSPIRE-HEP API client.

API docs: https://github.com/inspirehep/rest-api-doc
Rate limit: 15 requests per 5 seconds.
"""

from __future__ import annotations

import asyncio
import time

import httpx

from paper_search.models import PaperResult

BASE_URL = "https://inspirehep.net/api"

# Rate limiter: 15 requests per 5 seconds
_request_times: list[float] = []
_RATE_LIMIT = 15
_RATE_WINDOW = 5.0


async def _rate_limit() -> None:
    now = time.monotonic()
    # Remove timestamps outside the window
    while _request_times and now - _request_times[0] > _RATE_WINDOW:
        _request_times.pop(0)
    if len(_request_times) >= _RATE_LIMIT:
        sleep_time = _RATE_WINDOW - (now - _request_times[0])
        if sleep_time > 0:
            await asyncio.sleep(sleep_time)
    _request_times.append(time.monotonic())


def _parse_paper(hit: dict) -> PaperResult:
    """Parse an INSPIRE API result into a PaperResult."""
    meta = hit.get("metadata", hit)

    # Title
    titles = meta.get("titles", [])
    title = titles[0]["title"] if titles else "Untitled"

    # Authors
    authors_data = meta.get("authors", [])
    authors = [a.get("full_name", "") for a in authors_data[:20]]  # cap at 20

    # Abstract
    abstracts = meta.get("abstracts", [])
    abstract = abstracts[0].get("value", "") if abstracts else ""

    # arXiv ID
    arxiv_eprints = meta.get("arxiv_eprints", [])
    arxiv_id = arxiv_eprints[0].get("value") if arxiv_eprints else None

    # Categories
    categories = arxiv_eprints[0].get("categories", []) if arxiv_eprints else []

    # DOI
    dois = meta.get("dois", [])
    doi = dois[0].get("value") if dois else None

    # INSPIRE ID
    inspire_id = str(meta.get("control_number", ""))

    # Year
    date = meta.get("earliest_date", "")
    year = int(date[:4]) if date and len(date) >= 4 else None

    # Citation count
    citation_count = meta.get("citation_count")

    # Journal info
    pub_info = meta.get("publication_info", [])
    journal = None
    volume = None
    pages = None
    if pub_info:
        journal = pub_info[0].get("journal_title")
        volume = pub_info[0].get("journal_volume")
        pages = pub_info[0].get("page_start")
        page_end = pub_info[0].get("page_end")
        if pages and page_end:
            pages = f"{pages}-{page_end}"
        artid = pub_info[0].get("artid")
        if not pages and artid:
            pages = artid

    url = f"https://inspirehep.net/literature/{inspire_id}" if inspire_id else ""

    return PaperResult(
        title=title,
        authors=authors,
        abstract=abstract,
        arxiv_id=arxiv_id,
        doi=doi,
        inspire_id=inspire_id,
        year=year,
        citation_count=citation_count,
        source="inspire",
        url=url,
        categories=categories,
        journal=journal,
        volume=volume,
        pages=pages,
    )


async def search(
    query: str,
    max_results: int = 10,
    sort: str = "mostrecent",
) -> list[PaperResult]:
    """Search INSPIRE-HEP for papers.

    Args:
        query: INSPIRE search query (supports SPIRES syntax).
        max_results: Maximum number of results (1-50).
        sort: Sort order — "mostrecent" or "mostcited".
    """
    await _rate_limit()
    params = {
        "q": query,
        "size": min(max_results, 50),
        "sort": sort,
        "fields": "titles,authors,abstracts,arxiv_eprints,dois,"
        "control_number,earliest_date,citation_count,"
        "publication_info",
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{BASE_URL}/literature", params=params)
        resp.raise_for_status()
        data = resp.json()

    hits = data.get("hits", {}).get("hits", [])
    return [_parse_paper(hit) for hit in hits]


async def get_bibtex(identifier: str) -> str:
    """Fetch BibTeX from INSPIRE.

    Args:
        identifier: arXiv ID, DOI, or INSPIRE record number.
    """
    await _rate_limit()

    # Determine the endpoint based on identifier type
    if "/" in identifier and not identifier.startswith("10."):
        # Old-style arXiv ID like hep-th/9905111
        url = f"{BASE_URL}/arxiv/{identifier}"
    elif identifier.replace(".", "").replace("/", "").isdigit() and "." in identifier and not identifier.startswith("10."):
        # New-style arXiv ID like 2401.12345
        url = f"{BASE_URL}/arxiv/{identifier}"
    elif identifier.startswith("10."):
        # DOI
        url = f"{BASE_URL}/doi/{identifier}"
    elif identifier.isdigit():
        # INSPIRE record number
        url = f"{BASE_URL}/literature/{identifier}"
    else:
        # Try as arXiv ID
        url = f"{BASE_URL}/arxiv/{identifier}"

    headers = {"Accept": "application/x-bibtex"}
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()
        return resp.text


async def get_details(identifier: str) -> PaperResult | None:
    """Fetch full paper details from INSPIRE.

    Args:
        identifier: arXiv ID, DOI, or INSPIRE record number.
    """
    await _rate_limit()

    # Determine endpoint
    if identifier.startswith("10."):
        url = f"{BASE_URL}/doi/{identifier}"
    elif identifier.isdigit():
        url = f"{BASE_URL}/literature/{identifier}"
    else:
        url = f"{BASE_URL}/arxiv/{identifier}"

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(url)
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        data = resp.json()

    return _parse_paper(data)
