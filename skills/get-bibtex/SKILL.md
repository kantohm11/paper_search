---
name: get-bibtex
description: Fetch BibTeX citations for academic papers
user_invocable: true
---

# Get BibTeX

Fetch a BibTeX citation for an academic paper by its identifier.

## Usage

```bash
uv --directory PLUGIN_ROOT run paper-search bibtex "IDENTIFIER"
```

Replace `PLUGIN_ROOT` with the absolute path to this project's root directory.

### Supported identifier formats

| Format | Example |
|--------|---------|
| New-style arXiv ID | `2401.12345` |
| Old-style arXiv ID | `hep-th/9905111` |
| DOI | `10.1103/PhysRevLett.132.010601` |
| INSPIRE record number | `467400` |

### Examples

```bash
uv --directory PLUGIN_ROOT run paper-search bibtex "2401.12345"
uv --directory PLUGIN_ROOT run paper-search bibtex "hep-th/9802150"
uv --directory PLUGIN_ROOT run paper-search bibtex "10.1103/PhysRevLett.132.010601"
uv --directory PLUGIN_ROOT run paper-search bibtex "467400"
```

## How it works

1. Always tries INSPIRE-HEP first — produces the best-formatted BibTeX with proper cite keys
2. If INSPIRE doesn't have the paper, falls back to constructing BibTeX from arXiv or Semantic Scholar metadata
3. Fallback entries include a `% Note:` comment indicating the source

## Tips

- When the user asks for citations or references, use this command to fetch BibTeX
- The output can be directly appended to a `.bib` file
- For multiple papers, run the command once per identifier
- If you need to collect BibTeX for papers found via search, first search to get identifiers, then fetch BibTeX for each
