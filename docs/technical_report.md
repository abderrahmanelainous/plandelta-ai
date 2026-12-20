# PlanDelta AI | Technical report

## Question and scope

Can a reviewer trace a change to both PDF revisions, verify its quantity effect and distinguish it from page movement? The prototype targets one-view floor plans with labelled vector primitives. It uses visible evidence to support a human decision. It does not attempt production takeoff, regulatory checks or safety approval.

## Method

A seeded generator creates each layout and its changes before rendering the sources. Different seeds place partitions and select extra columns or wall runs. A geometry reader sees only document bytes. The scorer separately retains the expected IDs, edits and category totals. The workflow never receives the score key. The default demo uses seed 42. The generator is shared across all splits, so no result below demonstrates generalization to a new drawing convention.

The comparison fits a similarity transform from visible references. Geometric label gates suppress incompatible matches, then comparisons use a common point frame. Calibration uses separate written dimensions for each source. The UI retains raw source coordinates and supports per-record inspection. A naive comparator rasterizes each page at a maximum side of 840 pixels and flags a pair if more than 1% of gray levels change by more than 35. This baseline cannot identify objects. It is scored only for nuisance flags.

## Measured offline experiment

The development cases used seeds 100, 103, …, 142. A development run uncovered a door label intersecting another annotation. The generator separates those labels, the text extractor separates font families, and unmatched compact rectangles are flagged. After that change development recovered all 12 supported edits. The held-out run used seeds 7010–7054, three per scenario. It ran the portable sequential backend on Windows AMD64, CPython 3.12.14, Intel family 6 model 94, without a cloud model, native Tesseract, SciPy, Shapely or OpenCV. Runtime excludes generation, queue waiting, browser drawing and exports. Results are stored in [the manifest](../evaluation/metrics.json).

| Measure | Supported vector, 36 pairs | Ambiguous, 6 pairs | Scans, 3 pairs |
|---|---:|---:|---:|
| Detected symbols / expected | 1344 / 1344 | 280 / 280 | 0 / 112 |
| Change TP / FP / FN | 36 / 0 / 0 | 0 / 0 / 6 | 0 / 0 / 3 |
| Change F1 | 1.000 | 0 | 0 |
| Wall measurements / possible | 66 / 72 | 0 / 12 | 0 / 6 |
| Count measurements / possible | 144 / 144 | 0 / 24 | 0 / 12 |
| Processing p50 / p95, ms | 153.4 / 250.8 | 191.6 / 278.5 | 154.1 / 170.2 |

All nine withheld changes count as misses. Pooled precision is 36/36, recall is 36/45 and F1 is 72/81 (0.889). Detection requires matching revision slot, page, visible ID and class. An edit requires a matching visible ID and action. These are identifier-based metrics. The extraction test checks exact source boxes for the reference fixture. The score does not evaluate arbitrary bounding box localization or unlabeled detection.

For each unit, MAE is the mean absolute difference on available lines and WAPE divides their summed absolute error by summed absolute truth. Zero denominators yield null. Measured vector wall MAE was about 1.08 × 10⁻¹⁵ m with WAPE about 1.39 × 10⁻¹⁷. Count error was zero. This reflects exact synthetic dimensions, not a field measurement accuracy claim. Coverage across all inputs was 66/90 wall values and 144/180 counts. Both missing and contradictory scales withheld the affected B length in all 6/6 negatives.

The raw pixel comparator flagged 12/12 nuisance pairs. Registered geometry flagged 0/12. The rerender scenario uses a slight uniform scale and translation, not an independent scanner or PDF engine. All 171 change and quantity records had a nonempty set of resolvable entity or BOQ references. That metric checks identifier resolution even when only a BOQ source survives. It does not imply verified geometry on every page or measure reviewer agreement. The offline QA set repeated three answerable and two unanswerable questions across three mixed fixtures. It returned expected text and allowed IDs in 9/9 and abstained on 6/6. This small test is not an open-ended language evaluation.

## Failure analysis

- Seeds 7046–7048 duplicate a sheet. Seeds 7049–7051 change the identifier. The parser still recovers the symbols, but refuses to pair the pages. A human sheet mapping workflow would improve coverage.
- Seeds 7052–7054 are rasterized and noisy. Edge information alone cannot support a trustworthy scale or element identity. The baseline abstains on all three. Optional native OCR and ORB were unavailable here.
- Missing labels can still hide elements. A rotated title, atypical units, inconsistent label order, occluded vectors, invisible text or multiple scales can invalidate the assumptions. Exact role labels A/B in the UI denote input positions. See the PDF for printed revision text.
- QA returns extractive quotations. A contradiction warning does not resolve which specification controls. Annotations never alter geometric calculations. Duplicate BOQ rows must be fixed in the source.
- The SDK adapter constrains output to evidence selection. Free-form multimodal interpretation, learned symbol detection, room area calculation, user remapping, a resumable LangGraph human interrupt, provider response caching and production authentication remain future work.

## Verification record

| Command or check | Result |
|---|---|
| python -m unittest discover -v | 20 passed after fixing a Windows quota database handle leak |
| python -m compileall -q backend scripts tests evaluation migrations | Passed |
| python -m scripts.fixtures | Generated A and B, spec, CSV and separate truth |
| python -m evaluation.benchmark --dev | 15 development comparisons |
| python -m evaluation.benchmark | 45 held-out pairs, nine missed changes |
| python -m backend.api | Portable server, SQLite migration on fresh storage, worker and UI verified |
| node frontend/journey.cjs | Four browser check groups passed under Chrome 159 via installed Playwright 1.62.1. Script supplied to Node on stdin with --preserve-symlinks because of the host path restrictions |
| JS syntax on workspace.js, journey.cjs, vite.config.js | Passed with node --check via stdin and module mode where applicable |
| npm --prefix frontend test and npm --prefix frontend run build | Could not run Vitest or tsc. Vite build did not start |
| Ruff, pytest, Alembic, expanded API and optional libraries | Unavailable. PyPI and npm downloads blocked. No clean network installation validated |
| Live Gemini | No call, token usage or account-specific access verified. Transport, consent and response constraints tested with doubles only |

Desktop and phone screenshots came from the real browser. Checks included both source links, filtering with keyboard selection, file upload, nested review, release and PDF download, specification citation, empty project, malformed PDF and mobile horizontal overflow. There was no formal accessibility audit.

## Next validation

Obtain written rights for anonymized, real revision pairs. Split by site and drawing author before tuning. Include vector, raster, skew, distinct title conventions, multi-scale pages, additions and no-change controls. Have two independent quantity surveyors label geometry, calibration, changes and acceptable units, then adjudicate disagreements. Freeze thresholds on development projects and publish page- and project-level coverage, confidence intervals, localization error, change precision/recall, measurement error by unit, false releases and time saved in a blinded review. Evaluate model-assisted ranking separately against local retrieval with consent, cost, citation accuracy and abstention tracking.

## References

The public problem descriptions informed the independent project scope. There is no customer relationship, proprietary input or copied interface.

- [Drawing comparison](https://miragemetrics.com/construction/plan-revision-comparison), [takeoff and estimating](https://miragemetrics.com/construction/takeoff-estimating)
- [Gemini API](https://ai.google.dev/gemini-api/docs/), [Gemini 3.1 Flash-Lite](https://aistudio.google.com/docs/models/gemini-3.1-flash-lite), [pricing](https://ai.google.dev/gemini-api/docs/pricing), [API key management](https://ai.google.dev/gemini-api/docs/api-key)
- [Structured output](https://ai.google.dev/gemini-api/docs/structured-output), [document processing](https://ai.google.dev/gemini-api/docs/document-processing), [Google Gen AI Python SDK](https://googleapis.github.io/python-genai/)
- [pdfplumber](https://github.com/jsvine/pdfplumber), [PDFium Python wrappers](https://pypdfium2.readthedocs.io/), [SQLite FTS5](https://sqlite.org/fts5.html), [SciPy assignment](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html)
