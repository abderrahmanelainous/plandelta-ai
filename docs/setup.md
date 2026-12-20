# Installation and configuration

## Quick start

Use CPython 3.12 with SQLite FTS5. From the root of your local checkout, run the following commands in PowerShell.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-compatible.txt
.\.venv\Scripts\python -m backend.api
~~~

On Linux, macOS or a private remote workspace use the following commands.

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-compatible.txt
python -m backend.api
~~~

Open [the workspace](http://127.0.0.1:8765). The first visit creates a real project from generated files and queues local analysis. Subsequent visits reopen the last project. Use Ctrl+C to stop the server. Activate the virtual environment for the remaining commands or use its Python executable explicitly.

The portable path needs no Node build, GPU, model download or Docker. The core dependency snapshot is in requirements.lock. It reflects this Windows runtime. For an exact environment match, install requirements.lock in a separate environment and rerun the tests. Keep your local working data private. No authentication is included.

## Walkthrough

1. In Compare, choose the numbered W8 change. The labelled span grows from 4.25 m to 5.45 m. Open its two source references and compare them with the overlay. Drag to pan and use Fit to reset.
2. Open Aligned to see the registration residual and inliers. Switch to Side by side for full title blocks. The overlay uses A as its frame and clips the outer B margins.
3. Open Quantities. The wall total goes from 76.575 to 77.775 m. The fictional BOQ lists 72,000 mm. Verify the +5.775 m variance. A replaced column leaves the total count unchanged.
4. Ask about door D2. Follow the cited specification passage. The question buttons are examples drawn from the default fixture.
5. In Review log record a decision and rationale for each of the five changes and three quantities. A corrected entry retains the original value. Release report enables reviewed PDF and CSV. An edit invalidates that release. This records review only.
6. To test other inputs run the generator. In Projects → New project, upload A.pdf, B.pdf, spec.pdf and boq.csv, then select Run analysis. The included examples directory contains a ready-to-upload set. Never upload truth.json.

~~~bash
python -m scripts.fixtures --case mixed --seed 42
python -m scripts.fixtures --case conflict --seed 73
python -m scripts.fixtures --case scan --seed 74
~~~

The generator writes to data/generated/<seed>-<case>/ and holds the separate scoring key outside the API. Repeating the same arguments replaces only that generator output. Other cases include none, shift, rotate, scale, rerender, wall, door, column, add_remove, duplicate, renumber, missing and lost_refs.

## Input contract

- Each source is at most 5 MiB. Use unencrypted PDFs of 1–12 pages, each spanning 50–2500 pt per side and at most 3 million square points. A and B are upload slots. Print a distinct revision and matching unique SHEET ID on each corresponding page. Use a single floor plan with the conventions described in [architecture](architecture.md).
- The trusted subset consists of labelled rectangular wall runs, rectangular columns and square door swing frames. The sample is the reference drawing convention. Rooms, arbitrary CAD, materials, estimates and unlabeled plans are outside scope. Rotated page metadata or cropped media boxes cause abstention. In-plane drawing rotation is supported with good references.
- The optional specification is a text PDF. The BOQ is UTF-8 comma-separated CSV or first-sheet XLSX with columns item_id,label,quantity,unit,revision. Revision defaults to B. Use Wall with m or mm, Door or Column with ea, and one row per category. Decimal commas require quoting in CSV. Incompatible, repeated and unmapped rows need corrected input. Areas are unsupported. Unknown values stay blank in CSV.
- Use synthetic non-confidential files. PDF and workbook limits reduce risk but do not sandbox hostile parsers. Avoid arbitrary internet uploads.

## Gemini setup

No key is needed to compare drawings. The portable server supports the official Python SDK once installed. The bundled code has no secret. Manage or replace API keys in [Google AI Studio](https://aistudio.google.com/apikey). Check current pricing, region, model access and data-handling terms before opting in.

1. Install the SDK in the active virtual environment with `python -m pip install "google-genai>=1.56,<3"`.
2. Copy .env.example to .env in the repository root. Use a private text editor to set GEMINI_API_KEY to a fresh key. Alternatively use an environment secret. Existing environment variables take precedence. Do not place secrets in frontend files, screenshots or version control.
3. Keep GEMINI_MODEL=gemini-3.1-flash-lite or choose an available compatible model. Set GEMINI_ENABLED=true and ALLOW_EXTERNAL_AI=true only when authorized. Restart the backend.
4. Provider settings shows configuration without contacting Google. For an optional, potentially billable, single synthetic request run `python -m scripts.smoke --allow-one-cloud-request`. It sends a small generated square labelled C1 and two candidate captions. No live call was executed during development.
5. The automatic demo is always local. To opt in, create a fresh comparison from Projects, choose synthetic files and tick the consent checkbox. Questions require their own checkbox as well. Review Run details for the actual mode of each step. Model proposals select exact evidence or abstain. The service never delegates arithmetic or release to Gemini.

Default limits are 4 attempts per analysis, 12 per UTC day, 512 output tokens per call and a 15 second per-request timeout. A question starts a separate request budget under the same daily limit. These controls do not guarantee a free account or a spending cap. The app sends selected text and optional PNG crops inline. Provider retention and use are governed by your Google account terms. Do not enable billing merely to run this example.

## Optional expanded stack

The working portable entry point serves the shared JS workspace and executes a sequential graph fallback when extra libraries are unavailable. Additional source paths are included for FastAPI, Uvicorn, Alembic/SQLAlchemy migrations, LangGraph, SciPy assignment, Shapely lengths, OpenCV ORB fallback, native OCR and a React/TypeScript bootstrap using TanStack Query, Vite and Tailwind utilities. The React shell loads initial data and mounts the same interactive DOM workspace. Most UI logic lives in workspace.js. The expanded path was not run here because dependency downloads were blocked. There is no resolved npm or expanded Python lockfile.

~~~bash
python -m pip install -r requirements-full.txt
npm --prefix frontend install
npm --prefix frontend test
npm --prefix frontend run build
python -m uvicorn backend.full:app --host 127.0.0.1 --port 8765
~~~

Use a single worker. A built frontend/dist takes precedence over portable files. FastAPI serves its route schema at /docs. Optional OCR requires a separately installed Tesseract binary and English data on PATH in addition to pytesseract. Scans remain non-measurable. See [API paths](architecture.md).

## Reproduce the checks

~~~bash
python -m unittest discover -v
python -m compileall -q backend scripts evaluation migrations tests
python -m evaluation.benchmark --dev
python -m evaluation.benchmark
~~~

With Playwright installed, start a disposable server using a fresh PLANDELTA_DATA directory, generate the default seed and run the following from a second shell in the project directory. The journey creates demo projects and review events. Set BROWSER_CHANNEL=chrome to use an existing Chrome installation. Otherwise install Playwright Chromium separately. CAPTURE=1 refreshes the two screenshots.

~~~bash
python -m scripts.fixtures
node frontend/journey.cjs
~~~

The [evaluation report](../evaluation/report.md) and [machine-readable results](../evaluation/metrics.json) contain measured results from a single offline run. A benchmark run replaces those two local files. The development flag only prints. The [technical report](technical_report.md) describes failures and test coverage.

## Storage and remote work

No public deployment is required. In a private Codespace, use the Linux commands, keep port 8765 private, and forward it to localhost in your editor. For a browser-only private Codespaces URL, set PLANDELTA_PRIVATE_HOST to the exact forwarded hostname ending in .app.github.dev without a scheme or slash before launching. Set it only for your own private workspace. Do not expose the server publicly. This workflow has not been exercised here. Store credentials only as protected repository-specific Codespaces secrets. No secrets belong in the source archive.

The portable environment is the smaller option. Data defaults to data/local or the PLANDELTA_DATA directory set before launch. Previews render on demand. Files with the same SHA256, project and role reuse the same document. Analysis snapshots and decisions accumulate. To manage demo storage stop the server and run `python -m scripts.reset_demo` to list eligible projects. Use `python -m scripts.reset_demo --id DEMO_ID --confirm` only to erase that generated project and its review history. It rejects changed source sets and regular user projects. Keep backups of any work you want to retain.

If a run stalls after a crash, restart and allow the four-minute job lease to expire. Check Run details for provider or OCR limitations. For an occupied port set PLANDELTA_PORT to an unused local port. A release blocked by a missing scale or ambiguous sheet requires corrected inputs and a new comparison.

## Upgrading an existing workspace

PlanDelta AI opens an existing plantrace.db in place. New workspaces use plandelta.db. Configuration still accepts the legacy PLANTRACE_ environment variables. The new PLANDELTA_ variables take precedence.
