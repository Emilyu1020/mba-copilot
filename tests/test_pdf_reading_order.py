"""Regression for supervision cards interleaved by PDF coordinate sorting."""

import pymupdf

from serverless.backend import index as b


def test_landscape_cards_keep_their_authored_grouping_and_page_number():
    """A card heading stays next to its own description rather than a neighboring card."""
    doc = pymupdf.open()
    page = doc.new_page(width=960, height=540)
    page.insert_text((50, 100), "Approve")
    page.insert_text((50, 150), "HIGH RISK - EASY TO UNDO")
    page.insert_text((500, 100), "Assist")
    page.insert_text((500, 150), "HIGH RISK - HARD TO UNDO")
    result = b._extract_pdf_text_best_fidelity(doc.tobytes())
    doc.close()
    assert "[PDF page 1]" in result
    assert result.index("EASY TO UNDO") < result.index("Assist")
    assert result.index("Approve") < result.index("EASY TO UNDO")
