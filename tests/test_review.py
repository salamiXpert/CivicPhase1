"""Acceptance 3: a figure recorded for the review is reproduced by a plain query."""
import pytest

from civicpulse import dash_data as dd
from civicpulse import review
from civicpulse.config import ROOT
from conftest import d, row


@pytest.fixture
def con(env):
    rows = [row(f"L{i}", d(2 + i, "10:00"), d(2 + i, "12:00") if i % 4 else d(5 + i, "12:00")) for i in range(15)]
    rows += [row(f"W{i}", f"{2 + i:02d}-10-2026 08:00", f"{3 + i:02d}-10-2026 {8 + i % 10:02d}:00", typ="NO WATER") for i in range(20)]
    rows += [row("OPEN", f"20-10-2026 09:00"), row("OPEN2", "29-10-2026 09:00", "02-11-2026 09:00")]
    env.load("2026-03", [r for r in rows if "-03-" in r[1]])
    env.load("2026-10", [r for r in rows if "-10-" in r[1]])
    env.build("2026-11-05 12:00:00")
    return dd.connect(env.data)


def test_every_figure_agrees_between_the_measure_query_and_the_plain_query(con):
    results = review.compute(con)                 # raises if the two ever differ
    assert [r["figure"].key for r in results] == ["F1", "F2", "F3"]
    f3 = results[2]["value"]
    assert f3 == 2                                # OPEN, plus OPEN2 which closes on 2 Nov


def test_a_wrong_plain_query_is_caught(con, monkeypatch):
    bad = review.FIGURES[2].__class__(**{**review.FIGURES[2].__dict__, "plain_sql": "SELECT 12345"})
    monkeypatch.setattr(review, "FIGURES", [bad])
    with pytest.raises(AssertionError, match="F3"):
        review.compute(con)


def test_markdown_carries_both_queries_and_a_blank_form_for_the_review(con):
    text = review.markdown(review.compute(con), "2026-11-05 12:00:00", "abc123")
    assert text.count("```sql") == 6 and "Figures chosen at the review" in text and "abc123" in text


REAL = ROOT / "data" / "raw"


@pytest.mark.skipif(len(list(REAL.glob("KJSL_complaints_20*.csv"))) != 12, reason="client files not present")
def test_recorded_review_figures_are_not_stale():
    """docs/review_figures.md must be exactly what the current pipeline produces from the files."""
    c = dd.connect()
    fresh = review.markdown(review.compute(c), dd.options(c).as_of, review.fingerprint())
    assert (ROOT / "docs" / "review_figures.md").read_text(encoding="utf-8") == fresh
