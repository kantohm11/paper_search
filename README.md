# paper-search

Agent skills and CLI for searching academic papers and fetching BibTeX citations from INSPIRE-HEP, arXiv, and Semantic Scholar.

## Skills

- **search-papers** — search across academic databases
- **get-bibtex** — fetch BibTeX citations by identifier
- **get-paper-details** — retrieve full paper metadata

## CLI Usage

```bash
# Search
uv run paper-search search "quantum gravity" --source inspire

# BibTeX
uv run paper-search bibtex "2401.12345"

# Details
uv run paper-search details "hep-th/9802150"
```

## Development

```bash
uv sync --dev
uv run pytest
```
