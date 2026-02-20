"""Minimal MCP server for paper search.

Runs as a separate process so that API keys (e.g. S2_API_KEY) stay
in the server's environment and are never exposed to the calling agent.
"""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from paper_search.bibtex import construct_bibtex
from paper_search.clients import arxiv, inspire, semantic_scholar

mcp = FastMCP("paper-search")

_S2_API_KEY: str | None = os.environ.get("S2_API_KEY")


@mcp.tool()
async def search_papers(
    query: str,
    source: str = "inspire",
    max_results: int = 10,
    sort: str = "mostrecent",
) -> str:
    """Search for academic papers across INSPIRE-HEP, arXiv, or Semantic Scholar.

    Args:
        query: Search query string.
        source: Database to search — "inspire", "arxiv", or "semantic_scholar".
        max_results: Number of results (1-50).
        sort: Sort order — "mostrecent", "mostcited", or "relevance".
    """
    if source == "inspire":
        papers = await inspire.search(query, max_results=max_results, sort=sort)
    elif source == "arxiv":
        papers = await arxiv.search(query, max_results=max_results, sort=sort)
    elif source == "semantic_scholar":
        papers = await semantic_scholar.search(
            query, max_results=max_results, sort=sort, api_key=_S2_API_KEY
        )
    else:
        return f"Unknown source: {source}. Use 'inspire', 'arxiv', or 'semantic_scholar'."

    if not papers:
        return f"No results found for '{query}' on {source}."

    lines = [f"Found {len(papers)} results on {source}:\n"]
    for i, p in enumerate(papers, 1):
        lines.append(f"{i}. {p.format_short()}")
    return "\n".join(lines)


@mcp.tool()
async def get_bibtex(identifier: str) -> str:
    """Fetch a BibTeX citation for a paper.

    Args:
        identifier: Paper identifier — arXiv ID, DOI, or INSPIRE record number.
    """
    # Try INSPIRE first (best BibTeX formatting)
    try:
        bibtex = await inspire.get_bibtex(identifier)
        if bibtex and "@" in bibtex:
            return bibtex
    except Exception:
        pass

    # Fallback: construct from metadata
    paper = None
    try:
        if identifier.startswith("10."):
            paper = await semantic_scholar.get_paper(
                identifier, api_key=_S2_API_KEY
            )
        else:
            paper = await arxiv.get_paper(identifier)
            if paper is None:
                paper = await semantic_scholar.get_paper(
                    identifier, api_key=_S2_API_KEY
                )
    except Exception:
        pass

    if paper:
        note = (
            f"% Note: BibTeX constructed from {paper.source} metadata "
            f"(not found on INSPIRE)"
        )
        return f"{note}\n{construct_bibtex(paper)}"

    return f"Could not find BibTeX for identifier: {identifier}"


@mcp.tool()
async def get_paper_details(
    identifier: str, source: str = "inspire"
) -> str:
    """Get detailed metadata for a paper.

    Args:
        identifier: Paper identifier — arXiv ID, DOI, INSPIRE ID, or Semantic Scholar ID.
        source: Preferred source — "inspire", "arxiv", or "semantic_scholar".
    """
    paper = None

    try:
        if source == "inspire":
            paper = await inspire.get_details(identifier)
        elif source == "arxiv":
            paper = await arxiv.get_paper(identifier)
        elif source == "semantic_scholar":
            paper = await semantic_scholar.get_paper(
                identifier, api_key=_S2_API_KEY
            )
    except Exception:
        pass

    # Fallback chain
    if paper is None:
        for fallback in [inspire.get_details, arxiv.get_paper]:
            try:
                paper = await fallback(identifier)
                if paper:
                    break
            except Exception:
                continue
        if paper is None:
            try:
                paper = await semantic_scholar.get_paper(
                    identifier, api_key=_S2_API_KEY
                )
            except Exception:
                pass

    if paper is None:
        return f"Paper not found: {identifier}"

    return paper.format_detailed()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
