"""Construct BibTeX entries from paper metadata when INSPIRE is unavailable."""

from __future__ import annotations

import re
import unicodedata
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from paper_search.models import PaperResult


def _make_cite_key(paper: PaperResult) -> str:
    """Generate a cite key like 'Author:2024abc' from paper metadata."""
    # Use first author's last name
    # Handles "Last, First" and "First Last" formats
    if paper.authors:
        name = paper.authors[0]
        if "," in name:
            last_name = name.split(",")[0].strip()
        else:
            last_name = name.split()[-1]
        # Remove diacritics for ASCII cite key
        last_name = unicodedata.normalize("NFKD", last_name)
        last_name = last_name.encode("ascii", "ignore").decode()
        last_name = re.sub(r"[^a-zA-Z]", "", last_name)
    else:
        last_name = "Unknown"

    year = str(paper.year) if paper.year else "XXXX"

    # Use arXiv ID suffix or first 3 chars of title for uniqueness
    if paper.arxiv_id:
        # Handle both "2401.12345" and "cond-mat/0609441" formats
        aid = paper.arxiv_id
        if "/" in aid:
            suffix = aid.split("/")[-1][:3]
        elif "." in aid:
            suffix = aid.split(".")[-1][:3]
        else:
            suffix = aid[:3]
    elif paper.title:
        suffix = re.sub(r"[^a-z]", "", paper.title.lower())[:3]
    else:
        suffix = "xxx"

    return f"{last_name}:{year}{suffix}"


def _escape_bibtex(text: str) -> str:
    """Escape special BibTeX characters."""
    # Protect uppercase letters in titles with braces
    return text.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")


def construct_bibtex(paper: PaperResult) -> str:
    """Build a BibTeX entry from a PaperResult.

    Used as a fallback when INSPIRE doesn't have the paper.
    """
    cite_key = _make_cite_key(paper)
    entry_type = "article" if paper.journal else "misc"

    fields: list[str] = []
    fields.append(f'    title = "{{{_escape_bibtex(paper.title)}}}"')

    if paper.authors:
        authors_str = " and ".join(paper.authors)
        fields.append(f'    author = "{{{_escape_bibtex(authors_str)}}}"')

    if paper.year:
        fields.append(f"    year = \"{paper.year}\"")

    if paper.journal:
        fields.append(f'    journal = "{{{_escape_bibtex(paper.journal)}}}"')
    if paper.volume:
        fields.append(f'    volume = "{{{paper.volume}}}"')
    if paper.pages:
        fields.append(f'    pages = "{{{paper.pages}}}"')

    if paper.doi:
        fields.append(f'    doi = "{{{paper.doi}}}"')
    if paper.arxiv_id:
        fields.append(f'    eprint = "{{{paper.arxiv_id}}}"')
        fields.append('    archiveprefix = "{arXiv}"')
        if paper.categories:
            fields.append(f'    primaryclass = "{{{paper.categories[0]}}}"')

    fields_str = ",\n".join(fields)
    return f"@{entry_type}{{{cite_key},\n{fields_str}\n}}"
