---
name: search-papers
description: Search for academic papers on INSPIRE-HEP, arXiv, or Semantic Scholar
user_invocable: true
---

# Search Papers

Search for academic papers across INSPIRE-HEP, arXiv, and Semantic Scholar.

## Usage

Run the CLI via Bash:

```bash
uv --directory PLUGIN_ROOT run paper-search search "QUERY" [OPTIONS]
```

Replace `PLUGIN_ROOT` with the absolute path to this project's root directory.

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--source` | `inspire` | `inspire`, `arxiv`, or `semantic_scholar` |
| `--max-results` | `10` | Number of results (1-50) |
| `--sort` | `mostrecent` | `mostrecent`, `mostcited`, or `relevance` |
| `--json` | off | Output structured JSON instead of text |

### Examples

```bash
# INSPIRE — supports SPIRES query syntax
uv --directory PLUGIN_ROOT run paper-search search "a witten and t ads/cft"
uv --directory PLUGIN_ROOT run paper-search search "a maldacena j:jhep" --sort mostcited

# arXiv — natural language queries
uv --directory PLUGIN_ROOT run paper-search search "topological quantum error correction" --source arxiv

# Semantic Scholar — cross-disciplinary
uv --directory PLUGIN_ROOT run paper-search search "attention mechanism transformers" --source semantic_scholar --sort mostcited

# JSON output for further processing
uv --directory PLUGIN_ROOT run paper-search search "dark matter" --json
```

## Source Selection Guide

Choose the source based on the research field:

| Field | Recommended Source |
|-------|-------------------|
| High-energy physics (hep-th, hep-ph, hep-lat) | `inspire` |
| Mathematical physics, gravity (gr-qc) | `inspire` |
| Condensed matter (cond-mat) | `arxiv` |
| Quantum information (quant-ph) | `arxiv` |
| Mathematics | `arxiv` |
| Computer science, ML/AI | `semantic_scholar` |
| Cross-disciplinary search | `semantic_scholar` |
| Citation-count queries | `inspire` or `semantic_scholar` |
| Recent preprints (most up-to-date) | `arxiv` |

## INSPIRE Query Syntax

INSPIRE supports a powerful search syntax (SPIRES):

- Author: `a witten` or `a maldacena, j.`
- Exact author: `ea witten, edward`
- Title words: `t topological phases`
- arXiv category: `arxiv_category:hep-th`
- Journal: `j jhep` or `j phys.rev.lett.`
- Date range: `de 2023 and du 2024` (from/until)
- Citation count: `topcite 500+`
- Combine with `and`: `a witten and t string and de 2020`

For arXiv and Semantic Scholar, use plain natural-language queries.
