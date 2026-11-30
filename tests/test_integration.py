import json
import zipfile
from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfReader

from resume_tailor.cli import main
from resume_tailor.render import render

FIXTURES = Path(__file__).parent / "fixtures"


def test_render_formats_and_unicode(source, resume, rules, tmp_path):
    assert render(source, resume, rules, tmp_path / "output") == 1
    pdf = PdfReader(tmp_path / "output/resume.pdf")
    text = pdf.pages[0].extract_text()
    assert "35%" in text and "café" in text and "—" in text
    doc = Document(tmp_path / "output/resume.docx")
    assert "35%" in "\n".join(p.text for p in doc.paragraphs)
    assert not doc.tables
    with zipfile.ZipFile(tmp_path / "output/resume.docx") as archive:
        assert b"TargetMode=\"External\"" not in archive.read("word/_rels/document.xml.rels")


def test_pdf_determinism(source, resume, rules, tmp_path):
    for directory in ("a", "b"):
        render(source, resume, rules, tmp_path / directory)
    assert (tmp_path / "a/resume.pdf").read_bytes() == (tmp_path / "b/resume.pdf").read_bytes()


def test_overflow_publishes_nothing(source, resume, rules, tmp_path):
    source.education = ["Long education entry " * 90] * 10
    with pytest.raises(ValueError, match="Page budget exceeded"):
        render(source, resume, rules, tmp_path / "out")
    assert not list((tmp_path / "out").glob("*.pdf"))
    assert not list((tmp_path / "out").glob("*.docx"))


def test_unreviewed_blocks_render(source, resume, rules, tmp_path):
    resume.experiences[0].bullets[0].text = "Reduced PostgreSQL API latency by 35%."
    with pytest.raises(ValueError, match="review"):
        render(source, resume, rules, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_missing_unicode_glyph_fails(source, resume, rules, tmp_path):
    source.name = "测试"
    with pytest.raises(ValueError, match="glyphs"):
        render(source, resume, rules, tmp_path / "out")


def test_manual_cli_pipeline(tmp_path):
    source = str(FIXTURES / "source.json")
    resume = str(FIXTURES / "resume.json")
    assert main(["generate", "--source", source, "--jd", str(FIXTURES / "job.md"),
                 "--output", str(tmp_path / "prompt.json")]) == 0
    assert main(["validate", "--source", source, "--resume", resume,
                 "--output", str(tmp_path / "report.json")]) == 0
    assert main(["render", "--source", source, "--resume", resume,
                 "--output", str(tmp_path / "render")]) == 0


def test_mock_provider_generation(monkeypatch, tmp_path):
    monkeypatch.setattr("resume_tailor.cli.generate", lambda *args: (FIXTURES / "resume.json").read_text())
    assert main(["generate", "--agent", "openai", "--model", "test-model", "--source",
        str(FIXTURES / "source.json"), "--jd", str(FIXTURES / "job.md"),
        "--output", str(tmp_path / "draft.json")]) == 0
    assert json.loads((tmp_path / "draft.json").read_text())["experiences"]


def test_malicious_provider_cannot_write_code(monkeypatch, tmp_path):
    monkeypatch.setattr("resume_tailor.cli.generate", lambda *args: "import os; os.system('touch hacked')")
    assert main(["generate", "--agent", "openai", "--model", "test-model", "--source",
        str(FIXTURES / "source.json"), "--jd", str(FIXTURES / "job.md"),
        "--output", str(tmp_path / "draft.json")]) == 1
    assert not (tmp_path / "draft.json").exists()


def test_cli_review_then_render_and_stale_review(tmp_path):
    source = str(FIXTURES / "source.json")
    raw = json.loads((FIXTURES / "resume.json").read_text())
    raw["experiences"][0]["bullets"][0]["text"] = "Reduced PostgreSQL API latency by 35%."
    draft = tmp_path / "draft.json"
    draft.write_text(json.dumps(raw))
    report = tmp_path / "report.json"
    assert main(["validate", "--source", source, "--resume", str(draft),
                 "--output", str(report)]) == 2
    issue = json.loads(report.read_text())["issues"][0]["id"]
    review = tmp_path / "review.json"
    assert main(["review", "--source", source, "--resume", str(draft),
                 "--approve", issue, "--reviewer", "Synthetic Reviewer", "--rationale",
                 "Verified equivalent meaning against original", "--output", str(review)]) == 0
    assert main(["render", "--source", source, "--resume", str(draft), "--review", str(review),
                 "--output", str(tmp_path / "approved")]) == 0
    raw["experiences"][0]["bullets"][0]["text"] = "Owned PostgreSQL API latency reduction of 35%."
    draft.write_text(json.dumps(raw))
    assert main(["render", "--source", source, "--resume", str(draft), "--review", str(review),
                 "--output", str(tmp_path / "stale")]) == 1
    assert not (tmp_path / "stale").exists()
