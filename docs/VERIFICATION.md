# Verification record

Verified on 2026-11-30 using only the committed synthetic fixtures.

- Python 3.11 isolated environment: `pytest -q` — **41 passed**.
- `ruff check resume_tailor tests` — passed.
- `git diff --check` and Python compile checks — passed.
- All three API adapters tested with mocked SDKs, including system/user separation,
  JSON response configuration, environment credentials and redacted exceptions.
- CLI generation, validation, explicit human review, stale-review rejection and
  final PDF/DOCX generation exercised end to end.
- ReportLab PDF: one page; extracted `35%`, `café` and em dash preserved; two
  identical runs produce byte-identical PDFs in the tested environment.
- DOCX: valid python-docx round trip, no tables or external relationships. Converted
  with bundled LibreOffice to a one-page PDF and visually inspected. Title styling
  is explicitly black with inherited template borders removed.
- PDF and DOCX page images visually checked for clipping, overlap, broken glyphs
  and section ordering. Verification copies are private and not committed.
- Credential-pattern scan and staged-file inspection: no actual credentials,
  personal resume data or generated artifacts included. Ignore rules checked for
  `.env`, credentials, cookies, private files and company outputs.

Core test dependencies: Pydantic 2.14.4, ReportLab 4.5.1, python-docx 1.2.0,
pypdf 6.21.4, pytest 9.2.0. Visual QA also used the bundled Python 3.12 document
runtime and LibreOfficeDev 26.8.0.0 alpha. macOS document-directory access caused
an initial renderer stall; copying the synthetic DOCX to a temporary directory
resolved it. No application change or user document access was needed.

Live paid provider requests, live authenticated job fetching, Windows rendering,
all ATS vendors, and arbitrary bilingual/RTL layouts were not tested. GitHub CI
runs the suite on Python 3.11–3.13; local verification does not imply those hosted
runs have already finished. DOCX pagination and font availability remain dependent
on the recipient's word processor; inspect before submitting a real resume.
