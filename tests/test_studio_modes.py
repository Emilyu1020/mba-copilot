"""Protect document coverage and honest evidence handling in Knowledge Studio."""

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from serverless.backend import index as b

DOCS = [dict(id="a", filename="A.txt", chunks=10), dict(id="b", filename="B.txt", chunks=7)]


def passage(doc, score=0.8):
    """One source belonging to a given document."""
    return dict(
        id=doc + "_chunk_0", document_id=doc, filename=doc + ".txt", text="evidence", score=score
    )


def test_compare_requires_two_unique_documents():
    """Duplicate IDs cannot stand in for a second document."""
    with patch.object(b, "list_documents", return_value=DOCS):
        with pytest.raises(HTTPException) as err:
            b.studio_excerpts(
                b.ChatRequest(message="compare", mode="compare", document_ids=["a", "a"]),
                b.ChatSettings(),
            )
    assert err.value.status_code == 400


def test_comparison_retrieves_each_document_even_when_one_is_weaker():
    """A dominant source cannot push the other selected source out of context."""

    def query(_, **kwargs):
        return [passage(kwargs["document_ids"][0], 0.1 if kwargs["document_ids"] == ["b"] else 0.9)]

    with (
        patch.object(b, "list_documents", return_value=DOCS),
        patch.object(b, "generate_embedding", return_value=[1]),
        patch.object(b, "query_similar", side_effect=query) as search,
    ):
        excerpts, weak, note = b.studio_excerpts(
            b.ChatRequest(message="compare", mode="compare"), b.ChatSettings()
        )
    assert {p["document_id"] for p in excerpts} == {"a", "b"}
    assert search.call_count == 2
    assert weak
    assert "not exhaustive" in note


def test_summary_samples_beginning_middle_and_end_without_similarity_claims():
    """Summary covers spread-out positions instead of only question-nearest passages."""
    index = SimpleNamespace(
        fetch=lambda ids: SimpleNamespace(
            vectors={i: SimpleNamespace(metadata={"text": i}) for i in ids}
        )
    )
    with (
        patch.object(b, "list_documents", return_value=DOCS[:1]),
        patch.object(b, "get_pinecone_index", return_value=index),
        patch.object(b, "generate_embedding") as embed,
    ):
        excerpts, weak, note = b.studio_excerpts(
            b.ChatRequest(message="summary", mode="summarize"), b.ChatSettings()
        )
    assert [p["id"] for p in excerpts] == ["a_chunk_0", "a_chunk_3", "a_chunk_6", "a_chunk_9"]
    assert all(p["metadata"]["retrieval_kind"] == "sampled" for p in excerpts)
    assert "not every passage" in note
    embed.assert_not_called()
    assert not weak


def test_unavailable_document_is_not_silently_ignored():
    """A stale selection needs an explicit reload, not a misleading partial analysis."""
    with patch.object(b, "list_documents", return_value=DOCS):
        with pytest.raises(HTTPException):
            b.studio_excerpts(
                b.ChatRequest(message="insights", mode="insights", document_ids=["missing"]),
                b.ChatSettings(),
            )


def test_unknown_mode_rejected():
    """Server validates the mode instead of accepting arbitrary instructions."""
    with pytest.raises(ValidationError):
        b.ChatRequest(message="q", mode="invent")


@pytest.mark.parametrize("mode", ["summarize", "compare", "insights"])
def test_mode_instructions_and_sources_reach_generation(mode):
    """The API returns exactly the evidence actually passed to generation."""
    with (
        patch.object(b, "studio_excerpts", return_value=([passage("a")], False, "coverage")),
        patch.object(b, "generate_answer", return_value="result") as answer,
    ):
        result = asyncio.run(b.chat(b.ChatRequest(message="q", mode=mode)))
    assert result.mode == mode
    assert result.sources[0]["document_id"] == "a"
    assert b.MODE_INSTRUCTIONS[mode] in answer.call_args.kwargs["system_prompt"]
    assert result.coverage_note == "coverage"
