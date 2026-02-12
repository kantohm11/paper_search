import pytest
import httpx
import respx

from paper_search.clients import inspire


SEARCH_RESPONSE = {
    "hits": {
        "hits": [
            {
                "metadata": {
                    "titles": [{"title": "Anti-de Sitter Space and Holography"}],
                    "authors": [
                        {"full_name": "Witten, Edward"},
                    ],
                    "abstracts": [{"value": "A classic paper on AdS/CFT."}],
                    "arxiv_eprints": [
                        {"value": "hep-th/9802150", "categories": ["hep-th"]}
                    ],
                    "dois": [{"value": "10.4310/ATMP.1998.v2.n2.a2"}],
                    "control_number": 467400,
                    "earliest_date": "1998-02-20",
                    "citation_count": 12000,
                    "publication_info": [
                        {
                            "journal_title": "Adv.Theor.Math.Phys.",
                            "journal_volume": "2",
                            "page_start": "253",
                            "page_end": "291",
                        }
                    ],
                }
            }
        ],
        "total": 1,
    }
}

DETAIL_RESPONSE = {
    "metadata": {
        "titles": [{"title": "Anti-de Sitter Space and Holography"}],
        "authors": [{"full_name": "Witten, Edward"}],
        "abstracts": [{"value": "A classic paper on AdS/CFT."}],
        "arxiv_eprints": [{"value": "hep-th/9802150", "categories": ["hep-th"]}],
        "dois": [{"value": "10.4310/ATMP.1998.v2.n2.a2"}],
        "control_number": 467400,
        "earliest_date": "1998-02-20",
        "citation_count": 12000,
        "publication_info": [
            {
                "journal_title": "Adv.Theor.Math.Phys.",
                "journal_volume": "2",
                "page_start": "253",
                "page_end": "291",
            }
        ],
    }
}


@pytest.fixture(autouse=True)
def _clear_rate_limiter():
    """Reset rate limiter between tests."""
    inspire._request_times.clear()


@pytest.mark.asyncio
@respx.mock
async def test_search():
    respx.get(f"{inspire.BASE_URL}/literature").mock(
        return_value=httpx.Response(200, json=SEARCH_RESPONSE)
    )
    results = await inspire.search("witten ads/cft", max_results=5)
    assert len(results) == 1
    paper = results[0]
    assert paper.title == "Anti-de Sitter Space and Holography"
    assert paper.authors == ["Witten, Edward"]
    assert paper.arxiv_id == "hep-th/9802150"
    assert paper.doi == "10.4310/ATMP.1998.v2.n2.a2"
    assert paper.inspire_id == "467400"
    assert paper.year == 1998
    assert paper.citation_count == 12000
    assert paper.journal == "Adv.Theor.Math.Phys."
    assert paper.volume == "2"
    assert paper.pages == "253-291"
    assert paper.source == "inspire"


@pytest.mark.asyncio
@respx.mock
async def test_get_bibtex_by_arxiv():
    bibtex_text = '@article{Witten:1998qj,\n    title = "Anti-de Sitter Space"\n}'
    respx.get(f"{inspire.BASE_URL}/arxiv/hep-th/9802150").mock(
        return_value=httpx.Response(200, text=bibtex_text)
    )
    result = await inspire.get_bibtex("hep-th/9802150")
    assert "@article{Witten:1998qj" in result


@pytest.mark.asyncio
@respx.mock
async def test_get_bibtex_by_doi():
    bibtex_text = '@article{Witten:1998qj,\n    title = "Anti-de Sitter Space"\n}'
    respx.get(f"{inspire.BASE_URL}/doi/10.4310/ATMP.1998.v2.n2.a2").mock(
        return_value=httpx.Response(200, text=bibtex_text)
    )
    result = await inspire.get_bibtex("10.4310/ATMP.1998.v2.n2.a2")
    assert "@article{" in result


@pytest.mark.asyncio
@respx.mock
async def test_get_bibtex_by_inspire_id():
    bibtex_text = '@article{Witten:1998qj,\n    title = "Anti-de Sitter Space"\n}'
    respx.get(f"{inspire.BASE_URL}/literature/467400").mock(
        return_value=httpx.Response(200, text=bibtex_text)
    )
    result = await inspire.get_bibtex("467400")
    assert "@article{" in result


@pytest.mark.asyncio
@respx.mock
async def test_get_details_by_arxiv():
    respx.get(f"{inspire.BASE_URL}/arxiv/hep-th/9802150").mock(
        return_value=httpx.Response(200, json=DETAIL_RESPONSE)
    )
    paper = await inspire.get_details("hep-th/9802150")
    assert paper is not None
    assert paper.title == "Anti-de Sitter Space and Holography"
    assert paper.year == 1998


@pytest.mark.asyncio
@respx.mock
async def test_get_details_not_found():
    respx.get(f"{inspire.BASE_URL}/arxiv/9999.99999").mock(
        return_value=httpx.Response(404)
    )
    paper = await inspire.get_details("9999.99999")
    assert paper is None
