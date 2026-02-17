"""Paper search CLI — command-line interface for agent skills.

Provides subcommands for searching academic papers, fetching BibTeX citations,
and retrieving paper metadata from INSPIRE-HEP, arXiv, and Semantic Scholar.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from paper_search.bibtex import construct_bibtex
from paper_search.clients import arxiv, inspire, semantic_scholar


def _classify_identifier(identifier: str) -> str:
    """Classify an identifier as 'arxiv', 'doi', 'inspire', or 'semantic_scholar'."""
    identifier = identifier.strip()
    if identifier.startswith("10."):
        return "doi"
    if identifier.isdigit():
        return "inspire"
    if "/" in identifier and not identifier.startswith("10."):
        return "arxiv"
    parts = identifier.split(".")
    if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
        return "arxiv"
    if len(identifier) == 40 and all(c in "0123456789abcdef" for c in identifier):
        return "semantic_scholar"
    return "arxiv"


async def _search(args: argparse.Namespace) -> None:
    source = args.source
    try:
        if source == "inspire":
            papers = await inspire.search(
                args.query, max_results=args.max_results, sort=args.sort
            )
        elif source == "arxiv":
            papers = await arxiv.search(
                args.query, max_results=args.max_results, sort=args.sort
            )
        elif source == "semantic_scholar":
            papers = await semantic_scholar.search(
                args.query, max_results=args.max_results, sort=args.sort
            )
        else:
            print(
                f"Unknown source: {source}. Use 'inspire', 'arxiv', or 'semantic_scholar'.",
                file=sys.stderr,
            )
            sys.exit(1)

        if not papers:
            print(f"No results found for '{args.query}' on {source}.")
            return

        if args.json:
            results = []
            for p in papers:
                results.append({
                    "title": p.title,
                    "authors": p.authors,
                    "year": p.year,
                    "arxiv_id": p.arxiv_id,
                    "doi": p.doi,
                    "inspire_id": p.inspire_id,
                    "semantic_scholar_id": p.semantic_scholar_id,
                    "citation_count": p.citation_count,
                    "url": p.url,
                    "categories": p.categories,
                    "source": p.source,
                })
            print(json.dumps(results, indent=2))
        else:
            print(f"Found {len(papers)} results on {source}:\n")
            for i, paper in enumerate(papers, 1):
                print(f"{i}. {paper.format_short()}")

    except Exception as e:
        print(f"Error searching {source}: {e}", file=sys.stderr)
        sys.exit(1)


async def _bibtex(args: argparse.Namespace) -> None:
    identifier = args.identifier
    id_type = _classify_identifier(identifier)

    # Always try INSPIRE first for best BibTeX formatting
    try:
        bibtex = await inspire.get_bibtex(identifier)
        if bibtex and "@" in bibtex:
            print(bibtex)
            return
    except Exception:
        pass

    # Fallback: construct BibTeX from metadata
    try:
        paper = None
        if id_type == "arxiv":
            paper = await arxiv.get_paper(identifier)
        elif id_type == "doi":
            paper = await semantic_scholar.get_paper(identifier)
        elif id_type == "semantic_scholar":
            paper = await semantic_scholar.get_paper(identifier)

        if paper:
            print(
                f"% Note: BibTeX constructed from {paper.source} metadata "
                f"(not found on INSPIRE)"
            )
            print(construct_bibtex(paper))
            return
    except Exception:
        pass

    print(f"Could not find BibTeX for identifier: {identifier}", file=sys.stderr)
    sys.exit(1)


async def _details(args: argparse.Namespace) -> None:
    identifier = args.identifier
    source = args.source

    try:
        paper = None

        if source == "inspire":
            paper = await inspire.get_details(identifier)
        elif source == "arxiv":
            paper = await arxiv.get_paper(identifier)
        elif source == "semantic_scholar":
            paper = await semantic_scholar.get_paper(identifier)

        # Fallback chain
        if paper is None and source != "inspire":
            paper = await inspire.get_details(identifier)
        if paper is None and source != "arxiv":
            id_type = _classify_identifier(identifier)
            if id_type == "arxiv":
                paper = await arxiv.get_paper(identifier)
        if paper is None and source != "semantic_scholar":
            paper = await semantic_scholar.get_paper(identifier)

        if paper is None:
            print(f"Paper not found: {identifier}", file=sys.stderr)
            sys.exit(1)

        if args.json:
            print(json.dumps({
                "title": paper.title,
                "authors": paper.authors,
                "abstract": paper.abstract,
                "year": paper.year,
                "arxiv_id": paper.arxiv_id,
                "doi": paper.doi,
                "inspire_id": paper.inspire_id,
                "semantic_scholar_id": paper.semantic_scholar_id,
                "citation_count": paper.citation_count,
                "url": paper.url,
                "categories": paper.categories,
                "journal": paper.journal,
                "volume": paper.volume,
                "pages": paper.pages,
                "source": paper.source,
            }, indent=2))
        else:
            print(paper.format_detailed())

    except Exception as e:
        print(f"Error fetching paper details: {e}", file=sys.stderr)
        sys.exit(1)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="paper-search",
        description="Search academic papers and fetch BibTeX citations",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # search subcommand
    search_parser = subparsers.add_parser(
        "search", help="Search for papers across academic databases"
    )
    search_parser.add_argument("query", help="Search query string")
    search_parser.add_argument(
        "--source",
        choices=["inspire", "arxiv", "semantic_scholar"],
        default="inspire",
        help="Database to search (default: inspire)",
    )
    search_parser.add_argument(
        "--max-results",
        type=int,
        default=10,
        help="Number of results to return (default: 10)",
    )
    search_parser.add_argument(
        "--sort",
        default="mostrecent",
        help="Sort order: mostrecent, mostcited, relevance (default: mostrecent)",
    )
    search_parser.add_argument(
        "--json", action="store_true", help="Output results as JSON"
    )
    search_parser.set_defaults(func=_search)

    # bibtex subcommand
    bibtex_parser = subparsers.add_parser(
        "bibtex", help="Fetch BibTeX citation for a paper"
    )
    bibtex_parser.add_argument(
        "identifier",
        help="Paper identifier: arXiv ID, DOI, or INSPIRE record number",
    )
    bibtex_parser.set_defaults(func=_bibtex)

    # details subcommand
    details_parser = subparsers.add_parser(
        "details", help="Get detailed metadata for a paper"
    )
    details_parser.add_argument(
        "identifier",
        help="Paper identifier: arXiv ID, DOI, INSPIRE ID, or S2 paper ID",
    )
    details_parser.add_argument(
        "--source",
        choices=["inspire", "arxiv", "semantic_scholar"],
        default="inspire",
        help="Preferred source (default: inspire)",
    )
    details_parser.add_argument(
        "--json", action="store_true", help="Output results as JSON"
    )
    details_parser.set_defaults(func=_details)

    return parser


def main() -> None:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args()
    asyncio.run(args.func(args))


if __name__ == "__main__":
    main()
