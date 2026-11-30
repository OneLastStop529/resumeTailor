# Secure resume pipeline architecture

## Data flow and trust boundaries

1. A human curates `Source` JSON from original records. `init-source` assigns IDs
   without changing text or declaring evidence verified.
2. Local `Rules` and the generated `Resume` JSON Schema form the trusted system
   message. The JD and source evidence are JSON-encoded data in the user message.
3. OpenAI, Anthropic and OpenRouter return text. No tools, subprocesses, retrieval,
   generated imports, eval, exec or filesystem access are available to the model.
4. Strict JSON parsing rejects duplicate keys, code fences, non-finite numbers,
   invisible control characters and oversized documents. Pydantic rejects extra
   fields, coercions, missing evidence and empty experience/bullet lists.
5. Deterministic validation produces `Report` and `Issue` records. Human review
   is a separate local command; model output cannot supply approval fields.
6. Trusted ReportLab and python-docx code reads the same typed source and draft.
   Revalidation precedes rendering. Text is escaped for PDF markup and emitted as
   plain DOCX text with no external relationships. Files are staged until the PDF
   page gate and both renderers succeed. Output names are fixed and user-selected
   directories are never derived from model content.

## Evidence decisions

Source metadata is never rewritten by the model. Achievements have globally unique
IDs; generated experience selections reference the original experience and every
bullet cites achievements from that experience. Summary claims also cite evidence.
Skills are an exact subset of the curated source skill list. Source contact,
education, titles, dates and employers are copied directly.

Exact original achievement text can pass automatically if its evidence is verified.
All other wording is uncertain: lexical overlap cannot prove entailment, negation,
scope, skill ownership or leadership. Every rewrite/translation is therefore
blocked pending explicit human review. Unsupported skill list entries, unknown IDs,
wrong employer references and detected numeric changes are hard failures.

Numeric token multisets include years, percentages, counts, currency, versions and
ranges. A generated claim's numbers must fit one cited achievement. Selected
experience bullets must retain their cited numerical tokens. This is conservative:
merging achievements or changing numeric formatting may need source/draft correction.
Summary compression may omit metrics; selected achievement bullets may not.
Metric units, causality, number words and semantic changes are covered by the
mandatory rewrite review, not claimed to be automatically proven.

Approvals bind SHA-256 of canonical source + resume + rules, plus specific issue IDs,
reviewer and rationale. Changes invalidate them. This is an audit record under the
local user's trust boundary, not a signature or remote authorization mechanism.
A malicious local user can falsify source records or review files. Never give an
agent access to approval files/commands as part of this pipeline.

## Prompt injection and privacy

Prompt separation alone is not a guarantee. Security relies on the absence of
model tools, strict data-only schema, metadata isolation, evidence gates and human
review. Even if a JD overrides the model's instructions, its output cannot become
code or a final unreviewed factual rewrite. A hostile JD can still skew selection
or cause denial of service; inspect final relevance and completeness.

Provider errors are redacted; credentials are environment-only. The model receives
achievement/employer evidence and skills but not contact information or education.
Private JSON files use exclusive creation and mode 0600. Ignore rules cover common
credentials, cookies, resumes, prompts and artifacts; arbitrary files outside the
private directory can still be committed accidentally. Review staged changes.

## Rendering decisions and limits

ReportLab provides escaped, embedded-font PDF output; python-docx produces editable
single-column paragraphs. Both consume the exact same rows. PDF generation is
byte-deterministic in the tested environment (`invariant=1`); DOCX ZIP metadata
means binary reproducibility is not promised, though content/layout is deterministic.
PDF pagination is a hard gate. DOCX pagination depends on installed fonts and the
word processor and must be checked separately. No silent truncation, automatic
metric deletion, fallback glyph replacement or minimum-font-size squeeze is used.

UTF-8 and custom fonts support Unicode and reviewed translated text. Full bilingual
layout, RTL shaping and localized headings are future work. The default font is
limited; missing glyphs block output. Human-curated source truth, model relevance
quality, live provider compatibility and ATS vendor behavior cannot be guaranteed.

## Compatibility choices

OpenAI, Anthropic, OpenRouter, manual JSON and optional JD/text extraction helpers
remain. Wibey's tool-capable CLI is removed because its legacy mode could read/write
files and run commands under JD influence. Legacy match-score, automatic repair,
interview-preparation orchestration and generated Python reruns are not part of the
secure path. The standalone preparation-PDF utility remains separate from tailoring.
