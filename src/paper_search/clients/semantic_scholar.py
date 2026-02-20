"""Semantic Scholar API client.

API docs: https://api.semanticscholar.org/api-docs/
Rate limit: 100 requests per second (unauthenticated), 1 per second (authenticated).
"""

from __future__ import annotations

import asyncio
import time

import httpx

from paper_search.models import PaperResult

BASE_URL = "https://api.semanticscholar.org/graph/v1"

# Rate limiter: 100 requests per second
_request_times: list[float] = []
_RATE_LIMIT = 100
_RATE_WINDOW = 1.0

_FIELDS = (
    "paperId,externalIds,title,abstract,year,authors,"
    "citationCount,journal,publicationVenue,fieldsOfStudy,url"
)


async def _rate_limit() -> None:
    now = time.monotonic()
    while _request_times and now - _request_times[0] > _RATE_WINDOW:
        _request_times.pop(0)
    if len(_request_times) >= _RATE_LIMIT:
        sleep_time = _RATE_WINDOW - (now - _request_times[0])
        if sleep_time > 0:
            await asyncio.sleep(sleep_time)
    _request_times.append(time.monotonic())


def _parse_paper(data: dict) -> PaperResult:
    """Parse a Semantic Scholar paper object into a PaperResult."""
    external_ids = data.get("externalIds") or {}

    authors = [
        a.get("name", "") for a in (data.get("authors") or []) if a.get("name")
    ]

    # Journal info
    journal_data = data.get("journal") or {}
    journal_name = journal_data.get("name")
    volume = journal_data.get("volume")
    pages = journal_data.get("pages")

    # Categories from fieldsOfStudy
    categories = data.get("fieldsOfStudy") or []

    return PaperResult(
        title=data.get("title") or "Untitled",
        authors=authors,
        abstract=data.get("abstract") or "",
        arxiv_id=external_ids.get("ArXiv"),
        doi=external_ids.get("DOI"),
        semantic_scholar_id=data.get("paperId"),
        year=data.get("year"),
        citation_count=data.get("citationCount"),
        source="semantic_scholar",
        url=data.get("url") or "",
        categories=categories,
        journal=journal_name,
        volume=volume,
        pages=pages,
    )


async def search(
    query: str,
    max_results: int = 10,
    sort: str = "",
    api_key: str | None = None,
) -> list[PaperResult]:
    """Search Semantic Scholar for papers.

    Args:
        query: Search query string.
        max_results: Maximum number of results (1-100).
        sort: Sort field — "citationCount", "year", or "" for relevance.
        api_key: Optional Semantic Scholar API key for authenticated access.
    """
    await _rate_limit()

    params: dict[str, str | int] = {
        "query": query,
        "limit": min(max_results, 100),
        "fields": _FIELDS,
    }
    if sort:
        sort_map = {
            "mostcited": "citationCount:desc",
            "mostrecent": "year:desc",
            "citationCount": "citationCount:desc",
            "year": "year:desc",
        }
        if sort in sort_map:
            params["sort"] = sort_map[sort]

    headers = {}
    if api_key:
        headers["x-api-key"] = api_key

    async with httpx.AsyncClient(timeout=30, headers=headers) as client:
        resp = await client.get(f"{BASE_URL}/paper/search", params=params)
        resp.raise_for_status()
        data = resp.json()

    papers = data.get("data") or []
    return [_parse_paper(p) for p in papers]


async def get_paper(
    identifier: str, api_key: str | None = None
) -> PaperResult | None:
    """Fetch a single paper by ID.

    Args:
        identifier: Semantic Scholar paper ID, DOI (prefix with "DOI:"),
                    arXiv ID (prefix with "ARXIV:"), or other supported format.
        api_key: Optional Semantic Scholar API key for authenticated access.
    """
    await _rate_limit()

    # Auto-detect and format identifier
    if identifier.startswith("10."):
        paper_id = f"DOI:{identifier}"
    elif "/" in identifier or (
        "." in identifier and not identifier.startswith("10.")
    ):
        # Likely arXiv ID
        paper_id = f"ARXIV:{identifier}"
    else:
        paper_id = identifier

    headers = {}
    if api_key:
        headers["x-api-key"] = api_key

    async with httpx.AsyncClient(timeout=30, headers=headers) as client:
        resp = await client.get(
            f"{BASE_URL}/paper/{paper_id}", params={"fields": _FIELDS}
        )
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        data = resp.json()

    return _parse_paper(data)
