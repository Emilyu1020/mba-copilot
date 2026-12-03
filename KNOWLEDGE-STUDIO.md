# Knowledge Studio — Personal Knowledge Copilot

Customized from Malek Ben Sliman's MBA Copilot for the Session 5 course project.

## Modes

- **Ask:** original semantic question retrieval and evidence-backed answers.
- **Summarize:** evenly spaced passages from each selected document. The interface and model explicitly disclose partial coverage.
- **Compare:** independent semantic retrieval for each of 2–8 selected documents; compare shared ideas, differences, conflicts and missing evidence.
- **Generate Insights:** independent retrieval for each selected document; separate cited evidence, inferences, uncertainty and next actions.

All modes use the existing authenticated Next.js proxy and Python backend. No browser-side AI keys. Password protection, private Blob uploads, embeddings, Pinecone storage, document selection and source excerpts are preserved. Similarity is a retrieval score, not factual confidence. Summarized passages are labelled “Sampled passage” and never shown with a similarity percentage.

## Verification

Run the repository's lint, production build, JS tests, and Python tests before publishing. `tests/test_studio_modes.py` covers per-document retrieval, stale selections, duplicate IDs, summary coverage, mode validation, and propagation of mode instructions and actual citations.

`uv run --env-file .env python scripts/studio-evaluation.py --output <private-output-path>` records real model responses and source passages, comparing RAG with the same API model without document context. The baseline is explicitly not the ChatGPT web product. Evaluate its results against the original course pages; do not equate citation presence with correctness.

Secrets must only be entered through `npm run keys`. Reports and screenshots must omit credentials and must not fabricate successful runs.
