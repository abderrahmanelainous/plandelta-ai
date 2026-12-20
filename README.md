![PlanTrace AI — Wall W8 increases from 4.25 m to 5.45 m](docs/plantrace.svg)

<p align="center">
  <a href="#run-the-demo">Run the demo</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="evaluation/report.md">Benchmark</a> ·
  <a href="docs/technical_report.md">Technical report</a> ·
  <a href="docs/setup.md">Setup guide</a>
</p>

**PlanTrace AI** compares two architectural PDFs and shows where the drawing changed, how the change affects quantities and which findings need a reviewer. Each finding links back to the original sheet and region.

In the North Quay demo, wall **W8 grows by 1.20 m**. The revised wall total exceeds the bill of quantities by **5.775 m**. Those numbers answer different questions. PlanTrace shows the evidence behind both.

![PlanTrace workspace showing five numbered changes overlaid on the North Quay floor plan](docs/workspace.png)

<details>
<summary>View the mobile layout</summary>

<img src="docs/mobile.png" width="340" alt="Mobile comparison workspace with the change list below the drawing">

</details>

## Run the demo

Use Python 3.12 with SQLite FTS5. Start in the repository root. The default demo runs locally without an API key, GPU or frontend build.

**Windows · PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-compatible.txt
.\.venv\Scripts\python -m backend.api
```

**Linux and macOS**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-compatible.txt
python -m backend.api
```

Open [localhost:8765](http://127.0.0.1:8765). The first visit generates fictional drawings and runs the comparison. To inspect the inputs directly, open [revision A](examples/A.pdf), [revision B](examples/B.pdf), the [specification](examples/spec.pdf) and the [BOQ](examples/boq.csv).

## What to try

| View | What to inspect |
| --- | --- |
| **Compare** | Select W8 to see the two source regions. Switch to side by side and inspect the movement of door D2. |
| **Quantities** | Compare 76.575 m in A with 77.775 m in B and the 72 m BOQ. See why exchanging columns C3 and C4 leaves the count unchanged. |
| **Ask PlanTrace** | Ask “What does the specification say about door D2?” Follow the citation to the source passage. |
| **Review log** | Accept, correct or reject a finding. Release a reviewed PDF or CSV after every required item is resolved. Editing a decision invalidates release. |

## How it works

The Python backend extracts visible labels and vector paths, aligns matching sheets and compares elements in a shared coordinate frame. Two dimension anchors must agree within 1% before the system reports physical lengths. SQLite stores source hashes, evidence and review decisions.

Optional Gemini assistance ranks supplied evidence for review. Geometry, quantity calculations and report release remain deterministic. The [provider setup](docs/setup.md#gemini-setup) explains consent, limits and local fallback. Live model quality has not been evaluated.

## Evaluation

The offline benchmark contains **45 held-out synthetic pairs**. An edit counts as correct when its visible element ID and change type both match. Abstentions count as missed changes.

| Input | Pairs | Correct edits | False positives | Missed edits |
| --- | ---: | ---: | ---: | ---: |
| Supported vector drawings | 36 | 36 | 0 | 0 |
| Duplicate or renumbered sheets | 6 | 0 | 0 | 6 |
| Noisy scans | 3 | 0 | 0 | 3 |
| **Total** | **45** | **36** | **0** | **9** |

**Overall change F1 was 0.889.** Raw pixel differences flagged all 12 pairs with formatting changes alone. Registered comparison flagged none. The system withheld physical lengths in all six invalid-scale cases.

These results apply to one synthetic drawing convention. Scans and ambiguous sheet identities remain unresolved. The prototype supports labelled walls, doors and rectangular columns. It provides decision support only and cannot certify engineering work.

[Per-case results](evaluation/metrics.json) · [Failure analysis](docs/technical_report.md#failure-analysis) · [Input conventions](docs/setup.md#input-contract)

## Reproduce the checks

Run these commands in the activated Python environment.

```bash
python -m unittest discover -v
python -m evaluation.benchmark --dev
```

The [setup guide](docs/setup.md) covers the browser journey, optional expanded stack, full benchmark and private remote development. Use synthetic or authorized non-confidential inputs only.

---

Built by **Abderrahman Elainous** · [Contributing](CONTRIBUTING.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
