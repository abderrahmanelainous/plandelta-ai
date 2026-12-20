# Architecture and trust boundaries

## Data flow

```mermaid
flowchart TD
  I[PDF and BOQ intake] --> J[SQLite job lease]
  J --> D[Document parsing]
  D --> V[Geometry and calibration]
  V --> R[Sheet registration and matching]
  R --> Q[Quantities and BOQ]
  Q --> C[Verification]
  C --> T[Draft highlights]
  T --> H[Human review]
  H -->|Pending or blocked| F[Draft export]
  H -->|Complete and released| E[Reviewed export]
  H -->|Edit| H
```

## Modules and persistence

| Component | Responsibility |
|---|---|
| backend/api.py and full.py | Loopback transport, same-origin checks, typed request validation, optional ASGI schema |
| backend/store.py and schema.sql | Projects, generated document paths, job queue, review history and release checks |
| backend/extraction.py | PDF validation, word boxes, reference text, raster fallback, associations and scale |
| backend/geometry.py | Robust B-to-A similarity fit, sheet pairing, compatibility costs and change classification |
| backend/quantities.py | Full marked length, symbol counts, unit conversion and variance |
| backend/workflow.py and provider.py | Six processing stages, optional LangGraph, bounded model adapter |
| backend/qa.py and export.py | FTS5 search, source verification, CSV and PDF reports |
| frontend/workspace.js | Browser controls, projected evidence, reviews and export requests |
| scripts/fixtures.py and evaluation/benchmark.py | Synthetic source creation and independent scoring |

Projects own documents and comparison jobs by foreign key. Immutable bytes live at random paths with SHA256 integrity checks. A job stores the source ID map, version, configuration digest, provider opt-in, latest stage and JSON snapshot. Snapshot pages own text chunks, calibration anchors and entities. Sheet pairs carry B-to-A transformations. Changes and quantity lines carry references to entity and BOQ IDs. Final pages, changes, BOQ and quantities are also indexed in records by job and kind. The audit table is append-only at the API level. Corrections are attributed text annotations alongside original numbers. A reviewer can reject a result without forcing an alternative measurement.

The worker claims a job inside BEGIN IMMEDIATE. A 240-second lease renews after each stage. Expired jobs restart from their original sources, with two total attempts. The attempt number fences stale writes. A crash may repeat a consented provider request under the daily cap. The review pause is implemented as durable application state after the draft. Reviewed export requires all findings and quantity lines decided, no hard blockers, and an explicit final release as the last audit event. A sequence guard rejects stale edits. A display name is not authentication.

## Geometry

All source boxes are [left, top, right, bottom] in top-left PDF points. Native bottom-left coordinates use x minus the left crop offset and the crop top minus y. The source raster fills the matching SVG viewBox. Overlay transforms B and its annotations together into A. Side-by-side pages preserve each source frame. Viewport helpers invert zoom, offset and 90-degree rotations. Detection abstains on page metadata rotation and nonstandard crops. The in-plane alignment handles small rotations of the drawing itself.

The visible document convention uses SHEET A-101, REV A or REV B, a title containing PLAN, and distributed GRID1…GRID4 references. Render rectangular paths with the lower-left, lower-right, upper-right, upper-left order, filled with a visible stroke. Print W, C or D plus digits centred just above each element. A wall has aspect ratio above 5, a column below 2 and longest dimension below 31 points, and a door frame below 1.1 with width 31–60 points. Geometry must be at least 3 points wide and high. A candidate label must lie within 6 points of its expected edge. No OCR detection receives authoritative status. Incomplete labelling can defeat these heuristics.

Dimensions use numeric text with an adjacent m or mm unit just above the centre of a visible dimension segment longer than 40 points. Two distinct anchor starts are required and the largest and smallest inferred metres per point must agree within 1%. Calibration is per page. Missing scale invalidates lengths. A page with no identified members of a category yields unknown, since absence is not reliably proven.

Unique sheet IDs and consistent titles are required. The reference fitter considers two-point hypotheses, refits inliers by least squares and requires at least three inliers, 68% agreement, 15% bounding coverage, RMS residual ≤1.6 points, scale between 0.72 and 1.35 and absolute rotation below 10 degrees. The optional ORB fallback masks borders, applies a descriptor ratio test and requires ten inliers. Unregistered sheets do not generate geometric claims.

Assignment uses category, printed label, projected IoU, centroid displacement and logarithmic size ratios. A 130-point displacement bound applies for equal labels and 16 points otherwise. Each entity can remain unmatched at cost 0.75. SciPy supplies optimal assignment when installed. The measured portable path uses sorted greedy assignment. A label disagreement is uncertain. Resize takes precedence over movement. Thresholds are 1.5 points for column resizing, 2 points for other dimensions and 3 for motion. This can miss small edits. Wall quantity counts the full labelled long edge once, including glazing. Door and column counts use ea. BOQ agreement tolerance is 0.01 m or exact integer equality. Physical scale is never assumed from a printed ratio alone.

## Provider and QA

Document, ambiguous Vision, Verification and Reporting may each request one structured evidence selection from a shared model. No generated prose or measurements enter the authoritative records. Pydantic restricts output to known citation IDs, disposition, uncertainty and enumerated reason. The server dereferences selected IDs into exact quotations. This narrows the model to evidence ranking and extractive summaries. It cannot independently infer new labels, create tools or approve decisions. Citation membership alone does not establish semantic correctness.

The optional provider sends at most twelve short records and a single bounded image per call. Auth and permission failures stop that job's model path. A transient 429 or 503 permits one delayed retry under the cap. Other failures fall back to labelled local results. No remote files or model cache are used. The separate per-question path builds a temporary FTS5 index over that comparison's specification chunks, ranks by SQLite relevance, and returns original sources. Multiple hits trigger a caution, without resolving contractual precedence. A small injection filter is defense in depth, not a guarantee. Logs contain no hidden reasoning.

## HTTP contract

All POST bodies are JSON. Paths below use P for a project ID and J for a comparison ID. Preview coordinates and evidence are scoped to the selected job. Browser uploads use base64 JSON. There is no multipart route.

| Method and path | Input or result |
|---|---|
| GET /api/health and /api/metrics | Capability status or the saved benchmark |
| GET or POST /api/projects | List or create with name |
| POST /api/demo | Generate sources and enqueue an offline analysis |
| GET /api/projects/P | Source metadata and job history |
| POST /api/projects/P/documents | role, name, data as base64 |
| POST /api/projects/P/jobs | sources mapping A, B, optional spec and boq to IDs, plus optin |
| GET /api/projects/P/jobs/J | Progress, trace, errors, all records, pending and release state |
| GET /api/projects/P/jobs/J/preview/A/1 | Inert PNG, with A replaceable by B or spec |
| POST /api/projects/P/jobs/J/ask | question and optional optin |
| POST /api/projects/P/jobs/J/review | target, decision, reviewer, note, optional correction, latest seq or 0 |
| GET /api/projects/P/jobs/J/draft.pdf | draft or reviewed, with pdf or csv extension |

Malformed input yields 400 or 422, absent and cross-project IDs yield 404, and oversized requests yield 413. The API serves no raw uploads. CSV text cells with spreadsheet formula prefixes are escaped. The prototype does not isolate PDF decompression or malicious workbook parsing in a hardened process. Use only trusted synthetic input and private ports.
