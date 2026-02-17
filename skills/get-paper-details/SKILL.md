---
name: get-paper-details
description: Get detailed metadata for a specific academic paper
user_invocable: true
---

# Get Paper Details

Retrieve full metadata for a specific paper — title, authors, abstract, journal info, identifiers, and citation count.

## Usage

```bash
uv --directory PLUGIN_ROOT run paper-search details "IDENTIFIER" [OPTIONS]
```

Replace `PLUGIN_ROOT` with the absolute path to this project's root directory.

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--source` | `inspire` | Preferred source: `inspire`, `arxiv`, or `semantic_scholar` |
| `--json` | off | Output structured JSON instead of text |

### Supported identifier formats

| Format | Example |
|--------|---------|
| New-style arXiv ID | `2401.12345` |
| Old-style arXiv ID | `hep-th/9905111` |
| DOI | `10.1103/PhysRevLett.132.010601` |
| INSPIRE record number | `467400` |
| Semantic Scholar ID | 40-character hex string |

### Examples

```bash
# Get details from INSPIRE (default)
uv --directory PLUGIN_ROOT run paper-search details "hep-th/9802150"

# Get details from arXiv
uv --directory PLUGIN_ROOT run paper-search details "2401.12345" --source arxiv

# Get details as JSON
uv --directory PLUGIN_ROOT run paper-search details "10.1103/PhysRevLett.132.010601" --json
```

## How it works

1. Tries the preferred source first
2. If the paper is not found, falls back to other sources automatically:
   - INSPIRE -> arXiv (if identifier looks like arXiv) -> Semantic Scholar
3. Returns title, authors, abstract, year, journal info, identifiers, categories, citation count, and URL

## Tips

- Use `--json` when you need to extract specific fields programmatically
- This is useful after a search to get the full abstract or metadata for a specific paper
- The fallback chain means you usually don't need to guess the right source
