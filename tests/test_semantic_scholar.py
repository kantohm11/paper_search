import pytest
import httpx
import respx

from paper_search.clients import semantic_scholar as s2

SEARCH_RESPONSE = {
    "total": 1,
    "data": [
        {
            "paperId": "abc123",
            "externalIds": {
                "ArXiv": "2401.12345",
                "DOI": "10.1234/example",
            },
            "title": "Attention Is All You Need",
            "abstract": "We propose a new architecture based on attention.",
            "year": 2017,
            "authors": [
                {"authorId": "1", "name": "Ashish Vaswani"},
                {"authorId": "2", "name": "Noam Shazeer"},
            ],
            "citationCount": 90000,
            "journal": {"name": "NeurIPS", "volume": "30", "pages": "5998-6008"},
            "publicationVenue": None,
            "fieldsOfStudy": ["Computer Science"],
            "url": "https://www.semanticscholar.org/paper/abc123",
        }
    ],
}

PAPER_RESPONSE = {
    "paperId": "abc123",
    "externalIds": {"ArXiv": "2401.12345", "DOI": "10.1234/example"},
    "title": "Attention Is All You Need",
    "abstract": "We propose a new architecture based on attention.",
    "year": 2017,
    "authors": [
        {"authorId": "1", "name": "Ashish Vaswani"},
        {"authorId": "2", "name": "Noam Shazeer"},
    ],
    "citationCount": 90000,
    "journal": {"name": "NeurIPS", "volume": "30", "pages": "5998-6008"},
    "publicationVenue": None,
    "fieldsOfStudy": ["Computer Science"],
    "url": "https://www.semanticscholar.org/paper/abc123",
}


@pytest.fixture(autouse=True)
def _clear_rate_limiter():
    s2._request_times.clear()


@pytest.mark.asyncio
@respx.mock
async def test_search():
    respx.get(f"{s2.BASE_URL}/paper/search").mock(
        return_value=httpx.Response(200, json=SEARCH_RESPONSE)
    )
    results = await s2.search("attention is all you need", max_results=5)
    assert len(results) == 1
    paper = results[0]
    assert paper.title == "Attention Is All You Need"
    assert paper.authors == ["Ashish Vaswani", "Noam Shazeer"]
    assert paper.arxiv_id == "2401.12345"
    assert paper.doi == "10.1234/example"
    assert paper.semantic_scholar_id == "abc123"
    assert paper.year == 2017
    assert paper.citation_count == 90000
    assert paper.journal == "NeurIPS"
    assert paper.source == "semantic_scholar"


@pytest.mark.asyncio
@respx.mock
async def test_search_with_sort():
    respx.get(f"{s2.BASE_URL}/paper/search").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    results = await s2.search("attention", sort="mostcited")
    assert results == []


@pytest.mark.asyncio
@respx.mock
async def test_get_paper_by_arxiv_id():
    respx.get(f"{s2.BASE_URL}/paper/ARXIV:2401.12345").mock(
        return_value=httpx.Response(200, json=PAPER_RESPONSE)
    )
    paper = await s2.get_paper("2401.12345")
    assert paper is not None
    assert paper.title == "Attention Is All You Need"


@pytest.mark.asyncio
@respx.mock
async def test_get_paper_by_doi():
    respx.get(f"{s2.BASE_URL}/paper/DOI:10.1234/example").mock(
        return_value=httpx.Response(200, json=PAPER_RESPONSE)
    )
    paper = await s2.get_paper("10.1234/example")
    assert paper is not None


@pytest.mark.asyncio
@respx.mock
async def test_get_paper_not_found():
    respx.get(f"{s2.BASE_URL}/paper/ARXIV:9999.99999").mock(
        return_value=httpx.Response(404)
    )
    paper = await s2.get_paper("9999.99999")
    assert paper is None


@pytest.mark.asyncio
@respx.mock
async def test_search_sends_api_key_header():
    route = respx.get(f"{s2.BASE_URL}/paper/search").mock(
        return_value=httpx.Response(200, json=SEARCH_RESPONSE)
    )
    await s2.search("attention", api_key="test-key-123")
    assert route.called
    request = route.calls.last.request
    assert request.headers["x-api-key"] == "test-key-123"


@pytest.mark.asyncio
@respx.mock
async def test_search_no_api_key_header_when_none():
    route = respx.get(f"{s2.BASE_URL}/paper/search").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    await s2.search("attention")
    assert route.called
    request = route.calls.last.request
    assert "x-api-key" not in request.headers


@pytest.mark.asyncio
@respx.mock
async def test_get_paper_sends_api_key_header():
    route = respx.get(f"{s2.BASE_URL}/paper/ARXIV:2401.12345").mock(
        return_value=httpx.Response(200, json=PAPER_RESPONSE)
    )
    await s2.get_paper("2401.12345", api_key="test-key-456")
    assert route.called
    request = route.calls.last.request
    assert request.headers["x-api-key"] == "test-key-456"


@pytest.mark.asyncio
@respx.mock
async def test_get_paper_no_api_key_header_when_none():
    route = respx.get(f"{s2.BASE_URL}/paper/ARXIV:2401.12345").mock(
        return_value=httpx.Response(200, json=PAPER_RESPONSE)
    )
    await s2.get_paper("2401.12345")
    assert route.called
    request = route.calls.last.request
    assert "x-api-key" not in request.headers
