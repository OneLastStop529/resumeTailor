# Contributing

Use Python 3.11+, install `pip install -e '.[dev,providers]'`, then run `pytest -q`
and `ruff check resume_tailor tests`. Use only synthetic fixtures with reserved
example domains. Never commit real personal information, cookies, tokens or outputs.

All model output must stay data-only. Keep the shared typed schema, evidence
validation and human-review gates in the render path. Add tests for meaningful
behavior changes, including bypass attempts. Read docs/ARCHITECTURE.md before
changing trust boundaries. PRs should include tests, migration notes and limitations.
