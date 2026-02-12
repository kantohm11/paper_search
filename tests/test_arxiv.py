import pytest
import httpx
import respx

from paper_search.clients import arxiv

SAMPLE_ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
      xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2401.12345v1</id>
    <title>Quantum Error Correction
  in Topological Codes</title>
    <summary>We study topological quantum error correction codes
and derive new bounds on their performance.</summary>
    <published>2024-01-23T00:00:00Z</published>
    <author><name>Alice Smith</name></author>
    <author><name>Bob Jones</name></author>
    <category term="quant-ph" />
    <category term="cond-mat.str-el" />
    <arxiv:primary_category term="quant-ph" />
    <arxiv:doi>10.1103/PhysRevLett.132.010601</arxiv:doi>
    <arxiv:journal_ref>Phys. Rev. Lett. 132, 010601 (2024)</arxiv:journal_ref>
  </entry>
</feed>"""

SAMPLE_ATOM_NO_RESULTS = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
</feed>"""

SAMPLE_ATOM_ERROR = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/api/errors#1</id>
    <title>Error</title>
    <summary>incorrect id format for 999.999</summary>
  </entry>
</feed>"""


@pytest.fixture(autouse=True)
def _clear_rate_limiter():
    arxiv._last_request_time = 0.0


@pytest.mark.asyncio
@respx.mock
async def test_search():
    respx.get(arxiv.BASE_URL).mock(
        return_value=httpx.Response(200, text=SAMPLE_ATOM)
    )
    results = await arxiv.search("topological codes", max_results=5)
    assert len(results) == 1
    paper = results[0]
    assert paper.title == "Quantum Error Correction in Topological Codes"
    assert paper.authors == ["Alice Smith", "Bob Jones"]
    assert paper.arxiv_id == "2401.12345"
    assert paper.doi == "10.1103/PhysRevLett.132.010601"
    assert paper.year == 2024
    assert "quant-ph" in paper.categories
    assert "cond-mat.str-el" in paper.categories
    assert paper.journal == "Phys. Rev. Lett. 132, 010601 (2024)"
    assert paper.source == "arxiv"
    assert paper.url == "https://arxiv.org/abs/2401.12345"


@pytest.mark.asyncio
@respx.mock
async def test_search_skips_error_entries():
    respx.get(arxiv.BASE_URL).mock(
        return_value=httpx.Response(200, text=SAMPLE_ATOM_ERROR)
    )
    results = await arxiv.search("bad query")
    assert len(results) == 0


@pytest.mark.asyncio
@respx.mock
async def test_get_paper():
    respx.get(arxiv.BASE_URL).mock(
        return_value=httpx.Response(200, text=SAMPLE_ATOM)
    )
    paper = await arxiv.get_paper("2401.12345")
    assert paper is not None
    assert paper.arxiv_id == "2401.12345"
    assert paper.title == "Quantum Error Correction in Topological Codes"


@pytest.mark.asyncio
@respx.mock
async def test_get_paper_not_found():
    respx.get(arxiv.BASE_URL).mock(
        return_value=httpx.Response(200, text=SAMPLE_ATOM_ERROR)
    )
    paper = await arxiv.get_paper("999.999")
    assert paper is None


@pytest.mark.asyncio
@respx.mock
async def test_get_paper_empty_feed():
    respx.get(arxiv.BASE_URL).mock(
        return_value=httpx.Response(200, text=SAMPLE_ATOM_NO_RESULTS)
    )
    paper = await arxiv.get_paper("0000.00000")
    assert paper is None
