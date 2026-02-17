"""Tests for the paper-search CLI."""

import json

import pytest
import httpx
import respx

from paper_search.cli import build_parser, _classify_identifier, _search, _bibtex, _details
from paper_search.clients import inspire, arxiv
from paper_search.clients import semantic_scholar as s2


# ── Identifier classification ──────────────────────────────────────


def test_classify_arxiv_new():
    assert _classify_identifier("2401.12345") == "arxiv"


def test_classify_arxiv_old():
    assert _classify_identifier("hep-th/9905111") == "arxiv"


def test_classify_doi():
    assert _classify_identifier("10.1103/PhysRevLett.132.010601") == "doi"


def test_classify_inspire():
    assert _classify_identifier("467400") == "inspire"


def test_classify_semantic_scholar():
    assert _classify_identifier("a" * 40) == "semantic_scholar"


def test_classify_unknown_defaults_arxiv():
    assert _classify_identifier("something-weird") == "arxiv"


# ── Parser ─────────────────────────────────────────────────────────


def test_parser_search_defaults():
    parser = build_parser()
    args = parser.parse_args(["search", "quantum gravity"])
    assert args.command == "search"
    assert args.query == "quantum gravity"
    assert args.source == "inspire"
    assert args.max_results == 10
    assert args.sort == "mostrecent"
    assert args.json is False


def test_parser_search_options():
    parser = build_parser()
    args = parser.parse_args([
        "search", "dark matter", "--source", "arxiv",
        "--max-results", "5", "--sort", "mostcited", "--json",
    ])
    assert args.source == "arxiv"
    assert args.max_results == 5
    assert args.sort == "mostcited"
    assert args.json is True


def test_parser_bibtex():
    parser = build_parser()
    args = parser.parse_args(["bibtex", "2401.12345"])
    assert args.command == "bibtex"
    assert args.identifier == "2401.12345"


def test_parser_details():
    parser = build_parser()
    args = parser.parse_args(["details", "hep-th/9802150", "--source", "arxiv", "--json"])
    assert args.command == "details"
    assert args.identifier == "hep-th/9802150"
    assert args.source == "arxiv"
    assert args.json is True


# ── Search command ─────────────────────────────────────────────────

INSPIRE_SEARCH_RESPONSE = {
    "hits": {
        "hits": [
            {
                "metadata": {
                    "titles": [{"title": "Test Paper"}],
                    "authors": [{"full_name": "Smith, John"}],
                    "abstracts": [{"value": "An abstract."}],
                    "arxiv_eprints": [{"value": "2401.00001", "categories": ["hep-th"]}],
                    "dois": [{"value": "10.1234/test"}],
                    "control_number": 12345,
                    "earliest_date": "2024-01-01",
                    "citation_count": 42,
                    "publication_info": [],
                }
            }
        ],
        "total": 1,
    }
}


@pytest.fixture(autouse=True)
def _clear_rate_limiters():
    """Reset all rate limiters between tests."""
    inspire._request_times.clear()
    arxiv._last_request_time = 0.0
    s2._request_times.clear()


@pytest.mark.asyncio
@respx.mock
async def test_search_text_output(capsys):
    respx.get(f"{inspire.BASE_URL}/literature").mock(
        return_value=httpx.Response(200, json=INSPIRE_SEARCH_RESPONSE)
    )
    parser = build_parser()
    args = parser.parse_args(["search", "test query"])
    await _search(args)
    captured = capsys.readouterr()
    assert "Found 1 results on inspire" in captured.out
    assert "Test Paper" in captured.out


@pytest.mark.asyncio
@respx.mock
async def test_search_json_output(capsys):
    respx.get(f"{inspire.BASE_URL}/literature").mock(
        return_value=httpx.Response(200, json=INSPIRE_SEARCH_RESPONSE)
    )
    parser = build_parser()
    args = parser.parse_args(["search", "test query", "--json"])
    await _search(args)
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert len(data) == 1
    assert data[0]["title"] == "Test Paper"
    assert data[0]["arxiv_id"] == "2401.00001"


@pytest.mark.asyncio
@respx.mock
async def test_search_no_results(capsys):
    respx.get(f"{inspire.BASE_URL}/literature").mock(
        return_value=httpx.Response(200, json={"hits": {"hits": [], "total": 0}})
    )
    parser = build_parser()
    args = parser.parse_args(["search", "nonexistent"])
    await _search(args)
    captured = capsys.readouterr()
    assert "No results found" in captured.out


# ── BibTeX command ─────────────────────────────────────────────────


@pytest.mark.asyncio
@respx.mock
async def test_bibtex_from_inspire(capsys):
    bibtex_text = '@article{Smith:2024abc,\n    title = "Test Paper"\n}'
    respx.get(f"{inspire.BASE_URL}/arxiv/2401.00001").mock(
        return_value=httpx.Response(200, text=bibtex_text)
    )
    parser = build_parser()
    args = parser.parse_args(["bibtex", "2401.00001"])
    await _bibtex(args)
    captured = capsys.readouterr()
    assert "@article{Smith:2024abc" in captured.out


@pytest.mark.asyncio
@respx.mock
async def test_bibtex_fallback_to_arxiv(capsys):
    """When INSPIRE fails, construct BibTeX from arXiv metadata."""
    respx.get(f"{inspire.BASE_URL}/arxiv/2401.00001").mock(
        return_value=httpx.Response(404)
    )
    arxiv_atom = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
      xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2401.00001v1</id>
    <title>Test Paper</title>
    <summary>An abstract.</summary>
    <published>2024-01-01T00:00:00Z</published>
    <author><name>John Smith</name></author>
    <category term="hep-th" />
    <arxiv:primary_category term="hep-th" />
  </entry>
</feed>"""
    respx.get(arxiv.BASE_URL).mock(
        return_value=httpx.Response(200, text=arxiv_atom)
    )
    parser = build_parser()
    args = parser.parse_args(["bibtex", "2401.00001"])
    await _bibtex(args)
    captured = capsys.readouterr()
    assert "% Note: BibTeX constructed from arxiv" in captured.out
    assert "@misc{" in captured.out
    assert "Test Paper" in captured.out


# ── Details command ────────────────────────────────────────────────

INSPIRE_DETAIL_RESPONSE = {
    "metadata": {
        "titles": [{"title": "Test Paper"}],
        "authors": [{"full_name": "Smith, John"}],
        "abstracts": [{"value": "An abstract."}],
        "arxiv_eprints": [{"value": "2401.00001", "categories": ["hep-th"]}],
        "dois": [{"value": "10.1234/test"}],
        "control_number": 12345,
        "earliest_date": "2024-01-01",
        "citation_count": 42,
        "publication_info": [],
    }
}


@pytest.mark.asyncio
@respx.mock
async def test_details_text_output(capsys):
    respx.get(f"{inspire.BASE_URL}/arxiv/2401.00001").mock(
        return_value=httpx.Response(200, json=INSPIRE_DETAIL_RESPONSE)
    )
    parser = build_parser()
    args = parser.parse_args(["details", "2401.00001"])
    await _details(args)
    captured = capsys.readouterr()
    assert "Title: Test Paper" in captured.out
    assert "Authors: Smith, John" in captured.out


@pytest.mark.asyncio
@respx.mock
async def test_details_json_output(capsys):
    respx.get(f"{inspire.BASE_URL}/arxiv/2401.00001").mock(
        return_value=httpx.Response(200, json=INSPIRE_DETAIL_RESPONSE)
    )
    parser = build_parser()
    args = parser.parse_args(["details", "2401.00001", "--json"])
    await _details(args)
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["title"] == "Test Paper"
    assert data["citation_count"] == 42


@pytest.mark.asyncio
@respx.mock
async def test_details_not_found(capsys):
    respx.get(f"{inspire.BASE_URL}/arxiv/9999.99999").mock(
        return_value=httpx.Response(404)
    )
    # Fallback chain also tries arXiv and Semantic Scholar
    arxiv_error = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/api/errors#1</id>
    <title>Error</title>
    <summary>not found</summary>
  </entry>
</feed>"""
    respx.get(arxiv.BASE_URL).mock(
        return_value=httpx.Response(200, text=arxiv_error)
    )
    respx.get(f"{s2.BASE_URL}/paper/ARXIV:9999.99999").mock(
        return_value=httpx.Response(404)
    )
    parser = build_parser()
    args = parser.parse_args(["details", "9999.99999"])
    with pytest.raises(SystemExit):
        await _details(args)
    captured = capsys.readouterr()
    assert "Paper not found" in captured.err
