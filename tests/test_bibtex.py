from paper_search.bibtex import construct_bibtex
from paper_search.models import PaperResult


def test_construct_bibtex_article():
    paper = PaperResult(
        title="Topological Phases of Matter",
        authors=["Kitaev, Alexei", "Preskill, John"],
        year=2006,
        arxiv_id="cond-mat/0609441",
        doi="10.1016/j.aop.2005.10.005",
        journal="Annals Phys.",
        volume="321",
        pages="2-111",
        categories=["cond-mat.mes-hall"],
    )
    bib = construct_bibtex(paper)
    assert "@article{" in bib
    assert "Kitaev:" in bib
    assert "2006" in bib
    assert "Topological Phases of Matter" in bib
    assert "Kitaev, Alexei and Preskill, John" in bib
    assert "cond-mat/0609441" in bib
    assert "cond-mat.mes-hall" in bib
    assert "10.1016/j.aop.2005.10.005" in bib


def test_construct_bibtex_misc_no_journal():
    paper = PaperResult(
        title="A Simple Paper",
        authors=["Smith, Jane"],
        year=2024,
        arxiv_id="2401.12345",
        categories=["hep-th"],
    )
    bib = construct_bibtex(paper)
    assert "@misc{" in bib
    assert "Smith:2024123" in bib
    assert "journal" not in bib


def test_construct_bibtex_no_authors():
    paper = PaperResult(title="Orphan Paper", year=2020)
    bib = construct_bibtex(paper)
    assert "Unknown:2020" in bib
    assert "author" not in bib


def test_construct_bibtex_special_chars():
    paper = PaperResult(
        title="N=4 Super Yang-Mills & Integrability",
        authors=["Müller, Hans"],
        year=2023,
    )
    bib = construct_bibtex(paper)
    assert r"N=4 Super Yang-Mills \& Integrability" in bib
    # Diacritics stripped from cite key
    assert "Muller:2023" in bib
