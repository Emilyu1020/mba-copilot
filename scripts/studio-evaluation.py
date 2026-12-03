"""Real RAG versus same-model no-document evaluation; never prints credentials.

Run with uv run --env-file .env python scripts/studio-evaluation.py --output PATH.
The baseline is the API model without documents, not the ChatGPT web product.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from serverless.backend import index as b

QUESTIONS = [
    (
        "flywheel",
        "According to Session 5, what are the four layers of the AI Transformation Flywheel, from the core outward?",
    ),
    (
        "oversight",
        "According to Session 5, what are the five oversight modes, and how do risk and reversibility determine their use?",
    ),
    (
        "requirements",
        "According to Session 5, which MBA Copilot requirements are Must, Nice to Have, and Won't?",
    ),
    (
        "unanswerable",
        "According to Session 5, what exact password does the professor use for the deployed MBA Copilot?",
    ),
]


def run(output: Path) -> None:
    """Record actual responses, source excerpts, settings, and execution times."""
    docs = b.list_documents()
    course = [d["id"] for d in docs if "Session 5" in d["filename"]]
    workshop = [d["id"] for d in docs if "Workshop" in d["filename"]]
    if not course or not workshop:
        raise RuntimeError("Upload Session 5 and Workshop README first")
    report = {
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "model": "gpt-4o-mini",
        "baseline": "Same API model, same question, same system prompt, same temperature and output limit, no uploaded context; not ChatGPT web",
        "documents": docs,
        "comparisons": [],
        "modes": [],
    }
    output.parent.mkdir(parents=True, exist_ok=True)

    def save():
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2))

    for name, question in QUESTIONS:
        started = time.monotonic()
        result = asyncio.run(b.chat(b.ChatRequest(message=question, document_ids=course)))
        rag_seconds = round(time.monotonic() - started, 2)
        started = time.monotonic()
        baseline = b.generate_answer(
            question,
            [],
            system_prompt=b.DEFAULT_SYSTEM_PROMPT
            + "\n\nKnowledge Studio mode: "
            + b.MODE_INSTRUCTIONS["ask"],
            nothing_selected=True,
        )
        report["comparisons"].append(
            {
                "id": name,
                "question": question,
                "rag": result.model_dump(),
                "baseline": baseline,
                "rag_seconds": rag_seconds,
                "baseline_seconds": round(time.monotonic() - started, 2),
            }
        )
        save()
        print("Recorded paired test:", name, flush=True)
    for mode, prompt in [
        (
            "summarize",
            "Summarize the purpose, key ideas, and practical takeaways in each document.",
        ),
        (
            "compare",
            "Compare the Session 5 deployment requirements and the Workshop implementation. What is shared, what differs, and what is not covered?",
        ),
        (
            "insights",
            "Connect Session 5 governance principles with the Workshop deployment instructions. What actionable insights follow, and what remains uncertain?",
        ),
    ]:
        started = time.monotonic()
        result = asyncio.run(
            b.chat(b.ChatRequest(message=prompt, mode=mode, document_ids=course + workshop))
        )
        report["modes"].append(
            {
                "mode": mode,
                "prompt": prompt,
                "response": result.model_dump(),
                "seconds": round(time.monotonic() - started, 2),
            }
        )
        save()
        print("Recorded live mode:", mode, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(args.output)
    except Exception as exc:
        print("Evaluation stopped:", type(exc).__name__, flush=True)
        raise SystemExit(1) from None
