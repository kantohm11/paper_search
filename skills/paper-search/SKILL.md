---
name: paper-search
description: Search academic papers and fetch BibTeX from INSPIRE-HEP, arXiv, and Semantic Scholar
user_invocable: false
---

# Paper Search

You have access to a paper search CLI with three commands. Run them via Bash using `uv --directory PLUGIN_ROOT run paper-search <command>`.

## Commands

### search
Search for papers across databases.

```bash
uv --directory PLUGIN_ROOT run paper-search search "QUERY" --source SOURCE
```

Choose the source based on the field:
- **inspire** (default): High-energy physics, mathematical physics, gravity, astrophysics. Supports SPIRES query syntax.
- **arxiv**: Broad preprint coverage. Condensed matter, quantum info, mathematics.
- **semantic_scholar**: Cross-disciplinary. Good for citation counts and non-physics papers.

### bibtex
Fetch BibTeX citations. Accepts arXiv IDs, DOIs, or INSPIRE record numbers.

```bash
uv --directory PLUGIN_ROOT run paper-search bibtex "IDENTIFIER"
```

### details
Retrieve full metadata for a specific paper.

```bash
uv --directory PLUGIN_ROOT run paper-search details "IDENTIFIER" --source SOURCE
```

## Quick Reference

| Need | Command |
|------|---------|
| Find HEP papers | `search "QUERY" --source inspire` |
| Find CS/ML papers | `search "QUERY" --source semantic_scholar` |
| Get BibTeX | `bibtex "ARXIV_ID_OR_DOI"` |
| Get full metadata | `details "IDENTIFIER"` |
| Recent preprints | `search "QUERY" --source arxiv` |
| Most cited | `search "QUERY" --sort mostcited` |
