"""Paper Search MCP Server.

Provides tools for searching academic papers and fetching BibTeX citations.
"""

from __future__ import annotations

import logging
import sys

from mcp.server.fastmcp import FastMCP

from paper_search.bibtex import construct_bibtex
from paper_search.clients import arxiv, inspire, semantic_scholar

# Log to stderr (critical for stdio transport)
logging.basicConfig(stream=sys.stderr, level=logging.INFO)
logger = logging.getLogger("paper_search")

mcp = FastMCP(
    "paper-search",
    instructions="Search academic papers and fetch BibTeX citations",
)


def _classify_identifier(identifier: str) -> str:
    """Classify an identifier as 'arxiv', 'doi', 'inspire', or 'semantic_scholar'."""
    identifier = identifier.strip()
    if identifier.startswith("10."):
        return "doi"
    if identifier.isdigit():
        return "inspire"
    # Old-style arXiv: category/YYMMNNN
    if "/" in identifier and not identifier.startswith("10."):
        return "arxiv"
    # New-style arXiv: YYMM.NNNNN
    parts = identifier.split(".")
    if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
        return "arxiv"
    # S2 paper IDs are 40-char hex
    if len(identifier) == 40 and all(c in "0123456789abcdef" for c in identifier):
        return "semantic_scholar"
    # Default: try as arXiv
    return "arxiv"


@mcp.tool()
async def search_papers(
    query: str,
    source: str = "inspire",
    max_results: int = 10,
    sort: str = "mostrecent",
) -> str:
    """Search for academic papers across multiple databases.

    Args:
        query: Search query. For INSPIRE, supports SPIRES syntax
               (e.g., "find a witten and t ads/cft", "a maldacena j:jhep").
               For arXiv/Semantic Scholar, use natural language.
        source: Database to search — "inspire", "arxiv", or "semantic_scholar".
        max_results: Number of results to return (1-50).
        sort: Sort order — "mostrecent" or "mostcited" (not all sources
              support all options).
    """
    try:
        if source == "inspire":
            papers = await inspire.search(query, max_results=max_results, sort=sort)
        elif source == "arxiv":
            papers = await arxiv.search(query, max_results=max_results, sort=sort)
        elif source == "semantic_scholar":
            papers = await semantic_scholar.search(
                query, max_results=max_results, sort=sort
            )
        else:
            return f"Unknown source: {source}. Use 'inspire', 'arxiv', or 'semantic_scholar'."

        if not papers:
            return f"No results found for '{query}' on {source}."

        lines = [f"Found {len(papers)} results on {source}:\n"]
        for i, paper in enumerate(papers, 1):
            lines.append(f"{i}. {paper.format_short()}")
        return "\n".join(lines)

    except Exception as e:
        logger.exception("Error in search_papers")
        return f"Error searching {source}: {e}"


@mcp.tool()
async def get_bibtex(
    identifier: str,
) -> str:
    """Fetch a BibTeX citation for a paper.

    Args:
        identifier: Paper identifier — arXiv ID (e.g., "2401.12345" or "hep-th/9905111"),
                    DOI (e.g., "10.1103/PhysRevLett.132.010601"),
                    or INSPIRE record number (e.g., "467400").
    """
    id_type = _classify_identifier(identifier)

    # Always try INSPIRE first — best BibTeX formatting
    try:
        bibtex = await inspire.get_bibtex(identifier)
        if bibtex and "@" in bibtex:
            return bibtex
    except Exception as e:
        logger.info("INSPIRE BibTeX lookup failed for %s: %s", identifier, e)

    # Fallback: construct BibTeX from arXiv or S2 metadata
    try:
        paper = None
        if id_type == "arxiv":
            paper = await arxiv.get_paper(identifier)
        elif id_type == "doi":
            paper = await semantic_scholar.get_paper(identifier)
        elif id_type == "semantic_scholar":
            paper = await semantic_scholar.get_paper(identifier)

        if paper:
            return (
                f"% Note: BibTeX constructed from {paper.source} metadata "
                f"(not found on INSPIRE)\n"
                + construct_bibtex(paper)
            )
    except Exception as e:
        logger.info("Fallback BibTeX construction failed for %s: %s", identifier, e)

    return f"Could not find BibTeX for identifier: {identifier}"


@mcp.tool()
async def get_paper_details(
    identifier: str,
    source: str = "inspire",
) -> str:
    """Get detailed metadata for a specific paper.

    Args:
        identifier: Paper identifier — arXiv ID, DOI, INSPIRE ID,
                    or Semantic Scholar paper ID.
        source: Preferred source — "inspire", "arxiv", or "semantic_scholar".
                Falls back to other sources if the paper isn't found.
    """
    try:
        paper = None

        if source == "inspire":
            paper = await inspire.get_details(identifier)
        elif source == "arxiv":
            paper = await arxiv.get_paper(identifier)
        elif source == "semantic_scholar":
            paper = await semantic_scholar.get_paper(identifier)

        # Fallback chain if not found on preferred source
        if paper is None and source != "inspire":
            paper = await inspire.get_details(identifier)
        if paper is None and source != "arxiv":
            id_type = _classify_identifier(identifier)
            if id_type == "arxiv":
                paper = await arxiv.get_paper(identifier)
        if paper is None and source != "semantic_scholar":
            paper = await semantic_scholar.get_paper(identifier)

        if paper is None:
            return f"Paper not found: {identifier}"

        return paper.format_detailed()

    except Exception as e:
        logger.exception("Error in get_paper_details")
        return f"Error fetching paper details: {e}"


def main() -> None:
    """Entry point for the MCP server."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
