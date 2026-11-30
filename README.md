# resumeTailor

Tailor a resume for mid-level and senior backend/platform engineering roles using
structured JSON, traceable evidence and trusted PDF/DOCX renderers. Model output is
never executable. The default PDF budget is **one page**; verified metrics stay intact.

## Setup

Python 3.11 or newer:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[providers,dev,convert]'
```

Provider credentials come only from `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or
`OPENROUTER_API_KEY` in your shell/secret manager. `.env.example` lists variables;
`.env` is not automatically loaded. Never pass secrets on command lines or commit them.
No credentials are needed for the manual workflow or tests.

## Quick start (synthetic data)

```sh
resume-tailor generate --source tests/fixtures/source.json \
  --jd tests/fixtures/job.md --agent manual --output private/prompt.json
resume-tailor validate --source tests/fixtures/source.json \
  --resume tests/fixtures/resume.json --output private/report.json
resume-tailor render --source tests/fixtures/source.json \
  --resume tests/fixtures/resume.json --output private/demo
```

The manual command writes a system/user message envelope containing the output
JSON schema. Send those messages to your chosen model and save **only its JSON
object** as `private/draft.json`. Markdown fences and Python are rejected.

For an API provider, choose its model explicitly:

```sh
resume-tailor generate --agent openai --model YOUR_MODEL \
  --source private/source.json --jd private/job.md --output private/draft.json
```

Use `--agent claude` or `--agent openrouter` for the other integrations. All calls
are text-only, bounded by timeouts, and receive no tools. Provider compatibility
requires JSON-object responses for OpenAI/OpenRouter; Anthropic uses strict local
JSON parsing. Model availability and rate limits depend on your account. Source
achievements and the JD are sent to the selected provider; contact fields are omitted.

## Prepare your evidence

Start from the structure in `tests/fixtures/source.json`, replacing the synthetic
content locally under `private/`. Enter your original employer, title, dates,
contact details, skills, education and achievement text. Do not infer facts from
a job description. Omit IDs initially and run:

```sh
resume-tailor init-source --input private/curated.json --output private/source.json
```

This assigns stable content-derived IDs. Keep IDs when editing or reordering
records. Achievement `verified` defaults to `false`; set it to `true` only after
checking your original records. IDs identify evidence, not proof of truth.
`bin/convert_resume_to_md.py` remains available for PDF/DOCX text extraction;
curating typed source JSON is a deliberate human step (no silent inferred employers).

## Validation and human review

```sh
resume-tailor validate --source private/source.json --resume private/draft.json \
  --output private/report.json
```

Exit codes: `0` ready/success, `2` validation findings, `1` schema/IO/provider/render
failure. Reports contain typed issues with codes, paths and stable review IDs.
Unknown evidence, unsupported skills, altered or removed bullet metrics, duplicates,
and wrong employers are errors. Empty/legacy schemas fail closed. Every generated
bullet and summary claim must cite source achievement IDs. Contact details, job
metadata and education come directly from the curated source, not the model.

Any paraphrase, translation or unverified original evidence needs human review.
Read the exact draft and cited originals; check skills, scope, seniority, negation,
causality, metric units and context. Approve specific **review** issue IDs:

```sh
resume-tailor review --source private/source.json --resume private/draft.json \
  --approve ISSUE_ID --reviewer 'Reviewer name' \
  --rationale 'Checked the cited original records and wording' --output private/review.json
resume-tailor render --source private/source.json --resume private/draft.json \
  --review private/review.json --output private/final
```

Repeat `--approve` for each reviewed issue. Hard errors cannot be approved. Review
files bind to the exact source, draft and rules; changes invalidate approvals.
Review is a local human attestation, not a cryptographic identity service. Keep
review files outside any model-accessible tooling. Render revalidates every time.
Use new output paths for each run; existing files are not overwritten.

## Rules, layout and Unicode

Copy/edit `config/tailoring_rules.json` and pass `--rules PATH` to **every** command
for that draft. It configures target roles, ranking priorities, language, bullet
budget and page budget. Packaged defaults are equivalent. Relevance is model
selection guidance; it never changes the evidence boundary or guarantees a match.

The ATS-oriented layout is single-column body text with conventional headings.
PDF overflow fails without publishing documents; select fewer achievements instead
of removing metrics or shrinking text. DOCX uses the same ordered content and
compact typography; pagination varies by word processor, so inspect it before use.

UTF-8 text is preserved. The included ReportLab Vera font covers common Latin
Unicode. Set `RESUME_FONT_PATH` to a trusted TrueType font covering all characters
for other scripts. Missing PDF glyphs fail explicitly. Install the same font in
Word/LibreOffice (DOCX references but does not embed it). A configurable language
and reviewed translations support future bilingual workflows; automatic bilingual
layout, RTL shaping and translated section headings are not implemented.

## Fetching job descriptions

Prefer saving a JD to `private/job.md`. Optional `python bin/fetch_jd.py HTTPS_URL
private/job.md` retains the existing text fetcher. LinkedIn cookies use only
`LINKEDIN_LI_AT`, exact HTTPS hostname checks, and are stripped on redirects.
Use trusted public URLs; this helper is a local CLI, not a server-side URL proxy.
All fetched text remains untrusted in the model prompt. Login-blocked sites may
require manually copying the JD.

## Tests and architecture

```sh
pytest -q
ruff check resume_tailor tests
```

Tests use only synthetic fixtures and mocked providers. They exercise schema,
evidence, injection payloads, review binding, metric preservation, Unicode,
overflow, deterministic PDF output, DOCX structure and the complete CLI flow.
See [architecture](docs/ARCHITECTURE.md), [migration](docs/MIGRATION.md) and
[verification](docs/VERIFICATION.md).

The old script-generation workflow and Wibey execution are intentionally removed.
Do not run previously generated `.py` files. Legacy Python entry points and the
shell launcher accept the new CLI arguments after installation. Security limits
and migrations are documented below; do not treat model wording as verified fact.
