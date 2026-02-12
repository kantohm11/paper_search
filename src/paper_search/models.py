from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PaperResult:
    """Unified paper representation across all sources."""

    title: str
    authors: list[str] = field(default_factory=list)
    abstract: str = ""
    arxiv_id: str | None = None
    doi: str | None = None
    inspire_id: str | None = None
    semantic_scholar_id: str | None = None
    year: int | None = None
    citation_count: int | None = None
    source: str = ""  # "inspire", "arxiv", "semantic_scholar"
    url: str = ""
    categories: list[str] = field(default_factory=list)
    journal: str | None = None
    volume: str | None = None
    pages: str | None = None

    def format_short(self) -> str:
        """One-line summary for search results."""
        authors_str = self._format_authors_short()
        year_str = f" ({self.year})" if self.year else ""
        ids = self._format_ids()
        cite_str = f" [{self.citation_count} citations]" if self.citation_count is not None else ""
        return f"{authors_str}{year_str}: {self.title}{ids}{cite_str}"

    def format_detailed(self) -> str:
        """Full metadata for get_paper_details."""
        lines = [f"Title: {self.title}"]
        if self.authors:
            lines.append(f"Authors: {', '.join(self.authors)}")
        if self.year:
            lines.append(f"Year: {self.year}")
        if self.journal:
            journal_str = self.journal
            if self.volume:
                journal_str += f" {self.volume}"
            if self.pages:
                journal_str += f", {self.pages}"
            lines.append(f"Journal: {journal_str}")
        if self.arxiv_id:
            lines.append(f"arXiv: {self.arxiv_id}")
        if self.doi:
            lines.append(f"DOI: {self.doi}")
        if self.inspire_id:
            lines.append(f"INSPIRE: {self.inspire_id}")
        if self.categories:
            lines.append(f"Categories: {', '.join(self.categories)}")
        if self.citation_count is not None:
            lines.append(f"Citations: {self.citation_count}")
        if self.url:
            lines.append(f"URL: {self.url}")
        if self.abstract:
            lines.append(f"\nAbstract: {self.abstract}")
        return "\n".join(lines)

    def _format_authors_short(self) -> str:
        if not self.authors:
            return "Unknown"
        if len(self.authors) == 1:
            return self.authors[0]
        if len(self.authors) == 2:
            return f"{self.authors[0]} and {self.authors[1]}"
        return f"{self.authors[0]} et al."

    def _format_ids(self) -> str:
        parts = []
        if self.arxiv_id:
            parts.append(f"arXiv:{self.arxiv_id}")
        if self.doi:
            parts.append(f"doi:{self.doi}")
        if parts:
            return " [" + ", ".join(parts) + "]"
        return ""
