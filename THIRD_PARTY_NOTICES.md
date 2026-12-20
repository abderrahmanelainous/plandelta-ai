# Provenance and dependency notes

The sample project, synthetic PDF drawing grammar, UI icon paths and generator are original for this prototype. Screenshots show the running local app. The project uses no external construction plans, downloaded model weights or client data.

The source archive does not redistribute third-party Python or Node packages. Review each installed distribution's license and notices before publishing a bundled build. The following is a dependency overview and is not a legal clearance.

| Component group | License considerations |
|---|---|
| CPython, SQLite | Python Software Foundation terms and SQLite public domain dedication |
| NumPy, SciPy, ReportLab | BSD-family terms and any included native-library notices |
| Pillow, pdfplumber, pdfminer.six, openpyxl, Pydantic | Pillow HPND and MIT-family package terms |
| pypdfium2 | Wrapper and PDFium binary notices, including bundled third-party code, must be reviewed separately |
| Shapely, GEOS | Shapely BSD terms and GEOS LGPL obligations for redistributed binaries |
| OpenCV, Tesseract, Google Gen AI | Check Apache 2.0 terms and bundled components. Hosted Gemini has independent service and data terms |
| FastAPI, Uvicorn, SQLAlchemy, Alembic, LangGraph | Check MIT or BSD package licenses and transitive dependencies |
| React, Vite, Tailwind CSS, TanStack Query, Vitest | MIT-family terms |
| TypeScript, Playwright | Apache 2.0. Browser binaries have separate terms |

Reference links are in docs/technical_report.md. Keep the upstream notices and validate actual installed versions when assembling any distribution.
