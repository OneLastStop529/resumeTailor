import copy

import pytest
from pydantic import ValidationError

from resume_tailor.cli import assign_ids
from resume_tailor.models import Resume, Review, Source
from resume_tailor.validation import validate


def codes(report):
    return {i.code for i in report.issues}


def test_verified_exact_passes(source, resume, rules):
    assert validate(source, resume, rules).ready


@pytest.mark.parametrize("field,value", [("skills", ["Rust"]), ("experiences", [])])
def test_unsupported_or_empty(source, resume, rules, field, value):
    raw = resume.model_dump()
    raw[field] = value
    if field == "experiences":
        with pytest.raises(ValidationError):
            Resume.model_validate(raw)
    else:
        assert "unsupported_skill" in codes(validate(source, Resume.model_validate(raw), rules))


@pytest.mark.parametrize("text,expected", [
    ("Reduced API latency by 99% through PostgreSQL query optimization.", "unsupported_metric"),
    ("Reduced API latency through PostgreSQL query optimization.", "lost_metric"),
    ("Led enterprise-wide PostgreSQL strategy with 35% latency reduction.", "changed_claim"),
    ("Built Rust APIs with 35% latency reduction.", "changed_claim"),
    ("Increased API latency by 35% through PostgreSQL query optimization.", "changed_claim"),
])
def test_claim_drift(source, resume, rules, text, expected):
    resume.experiences[0].bullets[0].text = text
    report = validate(source, resume, rules)
    assert not report.ready
    assert expected in codes(report)


def test_unknown_reference(source, resume, rules):
    resume.experiences[0].bullets[0].source_ids = ["invented"]
    assert "unknown_evidence" in codes(validate(source, resume, rules))


def test_wrong_employer(source, resume, rules):
    other = source.experiences[0].model_copy(deep=True)
    other.id = "other"
    other.achievements = [other.achievements[0]]
    other.achievements[0].id = "other_achievement"
    source.experiences.append(other)
    resume.experiences[0].bullets[0].source_ids = ["other_achievement"]
    assert "wrong_experience" in codes(validate(source, resume, rules))


def test_reviews_bound_to_all_inputs(source, resume, rules):
    source.experiences[0].achievements[0].verified = False
    report = validate(source, resume, rules)
    review = Review(input_digest=report.input_digest, reviewer="Test Reviewer",
                    rationale="Checked original record", approved_issue_ids=[i.id for i in report.issues])
    assert validate(source, resume, rules, review).ready
    rules.max_pages = 2
    assert "stale_review" in codes(validate(source, resume, rules, review))


def test_errors_cannot_be_approved(source, resume, rules):
    resume.skills.append("Unsupported")
    report = validate(source, resume, rules)
    review = Review(input_digest=report.input_digest, reviewer="Reviewer", rationale="Test",
                    approved_issue_ids=[i.id for i in report.issues])
    assert not validate(source, resume, rules, review).ready
    assert "invalid_approval" in codes(validate(source, resume, rules, review))


def test_ids_stable_across_reordering(source):
    raw = source.model_dump()
    for exp in raw["experiences"]:
        del exp["id"]
        for achievement in exp["achievements"]:
            del achievement["id"]
    original = assign_ids(copy.deepcopy(raw))
    raw["experiences"][0]["achievements"].reverse()
    reordered = assign_ids(raw)
    assert {a.id for a in original.experiences[0].achievements} == {
        a.id for a in reordered.experiences[0].achievements}
    assert assign_ids(original.model_dump()) == original


def test_duplicate_source_ids(source):
    raw = source.model_dump()
    raw["experiences"][0]["achievements"][1]["id"] = "ach_latency"
    with pytest.raises(ValidationError):
        Source.model_validate(raw)


def test_schema_rejects_self_approval_and_legacy_shape(resume):
    for key in ("approved", "DATA", "output_path", "code"):
        with pytest.raises(ValidationError):
            Resume.model_validate({**resume.model_dump(), key: True})


def test_summary_is_validated(source, resume, rules):
    from resume_tailor.models import Claim
    resume.summary = [Claim(text="Senior engineer with 20 years of experience", source_ids=["ach_latency"])]
    assert "unsupported_metric" in codes(validate(source, resume, rules))


def test_duplicate_and_budget(source, resume, rules):
    resume.experiences[0].bullets.append(resume.experiences[0].bullets[0])
    rules.max_bullets = 4
    assert {"duplicate_evidence", "bullet_budget"} <= codes(validate(source, resume, rules))
