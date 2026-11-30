"""Trusted text-only renderers. No markup, links, scripts or external resources."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from fontTools.ttLib import TTFont as FontInfo
from pypdf import PdfReader
from reportlab import rl_config
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate

from .models import Resume, Review, Rules, Source
from .validation import validate


def content(source: Source, resume: Resume):
    yield "name", source.name
    for line in source.contact:
        yield "body", line
    if resume.summary:
        yield "heading", "Summary"
        for claim in resume.summary:
            yield "body", claim.text
    if resume.skills:
        yield "heading", "Skills"
        yield "body", " · ".join(resume.skills)
    yield "heading", "Experience"
    experiences = {e.id: e for e in source.experiences}
    for selection in resume.experiences:
        original = experiences[selection.experience_id]
        yield "job", f"{original.title} | {original.company}"
        yield "body", " | ".join(x for x in [original.dates, original.location] if x)
        for claim in selection.bullets:
            yield "bullet", claim.text
    if source.education:
        yield "heading", "Education"
        for line in source.education:
            yield "body", line


def font_path():
    configured = os.environ.get("RESUME_FONT_PATH")
    if configured:
        if not Path(configured).is_file():
            raise ValueError("RESUME_FONT_PATH must point to a readable TrueType font")
        return configured
    for directory in rl_config.TTFSearchPath:
        candidate = Path(directory) / "Vera.ttf"
        if candidate.is_file():
            return str(candidate)
    raise ValueError("Set RESUME_FONT_PATH to a Unicode TrueType font")


def render(source: Source, resume: Resume, rules: Rules, output: Path,
           review: Review | None = None):
    report = validate(source, resume, rules, review)
    if not report.ready:
        raise ValueError("Validation or human review is outstanding; no documents generated")
    rows = list(content(source, resume))
    font = font_path()
    with FontInfo(font) as info:
        cmap = info.getBestCmap()
        missing = {ord(c) for _, text in rows for c in text if not c.isspace() and ord(c) not in cmap}
        family = info['name'].getDebugName(1) or "Resume Unicode"
    if missing:
        raise ValueError("Font lacks required Unicode glyphs; configure RESUME_FONT_PATH: "
                         + ", ".join(f"U+{c:04X}" for c in sorted(missing)))
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    if any(output.iterdir()):
        raise ValueError("Output is not empty; choose a new directory")
    pdfmetrics.registerFont(TTFont("ResumeFont", font))
    styles = {kind: ParagraphStyle(kind, fontName="ResumeFont", fontSize=size,
              leading=size * 1.25, spaceBefore=before, spaceAfter=after,
              keepWithNext=kind in ("name", "heading", "job"),
              leftIndent=9 if kind == "bullet" else 0)
              for kind, size, before, after in [
                  ("name", 18, 0, 6), ("heading", 11, 8, 4),
                  ("job", 10, 5, 2), ("body", 9.5, 0, 3), ("bullet", 9.5, 0, 4)]}
    # Stage both formats; overflow or encoding errors cannot publish a partial pair.
    with TemporaryDirectory(dir=output) as temp:
        pdf = Path(temp) / "resume.pdf"
        docx = Path(temp) / "resume.docx"
        story = [Paragraph(escape(("• " if kind == "bullet" else "") + text), styles[kind])
                 for kind, text in rows]
        SimpleDocTemplate(str(pdf), pagesize=(612, 792), leftMargin=40, rightMargin=40,
                          topMargin=36, bottomMargin=36, invariant=1,
                          title="Resume", author="").build(story)
        pages = len(PdfReader(pdf).pages)
        if pages > rules.max_pages:
            raise ValueError(f"Page budget exceeded: {pages}/{rules.max_pages}; select fewer bullets")
        document = Document()
        # Clear template-specific title borders/colors for portable plain-text layout.
        for style in document.styles:
            for border in style.element.xpath(".//w:pBdr"):
                border.getparent().remove(border)
        section = document.sections[0]
        section.page_width, section.page_height = Inches(8.5), Inches(11)
        section.top_margin = section.bottom_margin = Inches(0.5)
        section.left_margin = section.right_margin = Inches(40 / 72)
        normal = document.styles["Normal"]
        normal.font.name, normal.font.size = family, Pt(9.5)
        document.core_properties.author = ""
        document.core_properties.last_modified_by = ""
        for kind, text in rows:
            paragraph = document.add_paragraph()
            paragraph.style = "Title" if kind == "name" else "Normal"
            fmt = paragraph.paragraph_format
            fmt.space_before = Pt(styles[kind].spaceBefore)
            fmt.space_after = Pt(styles[kind].spaceAfter)
            fmt.line_spacing = 1.05
            fmt.keep_with_next = kind in ("name", "heading", "job")
            fmt.keep_together = True
            run = paragraph.add_run(("• " if kind == "bullet" else "") + text)
            run.font.name, run.font.size = family, Pt(styles[kind].fontSize)
            run.bold = kind in ("heading", "job")
            run.font.color.rgb = RGBColor(0, 0, 0)
        document.save(docx)
        for artifact in (pdf, docx):
            artifact.chmod(0o600)
            artifact.replace(output / artifact.name)
    return pages
