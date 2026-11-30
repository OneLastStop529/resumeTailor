"""Fail closed: lexical equality proves provenance; semantic edits require a human."""
import re
from collections import Counter

from .models import Issue, Report, Resume, Review, Rules, Source, digest

# Includes percentages, currency, decimals, ranges, years and version numbers.
METRIC = re.compile(r"(?:[$€£¥]\s*)?\d+(?:[,.]\d+)*(?:\s*[-–/]\s*\d+(?:[,.]\d+)*)?(?:\s*[+%]|\s*(?:ms|[kKmMbB])\b)?")


def metrics(text):
    return Counter(m.group().replace(" ", "") for m in METRIC.finditer(text))


def validate(source: Source, resume: Resume, rules: Rules, review: Review | None = None) -> Report:
    fingerprint = digest({"source": source.model_dump(), "resume": resume.model_dump(),
                          "rules": rules.model_dump()})
    issues = []

    def add(code, path, message, severity="error"):
        issues.append(Issue(id=digest([fingerprint, code, path])[:24], severity=severity,
                            code=code, path=path, message=message))

    evidence = {a.id: (e.id, a) for e in source.experiences for a in e.achievements}
    employers = {e.id for e in source.experiences}
    count = sum(len(e.bullets) for e in resume.experiences)
    if count > rules.max_bullets:
        add("bullet_budget", "experiences", "Select fewer bullets; never strip source metrics.")
    if resume.language != rules.language:
        add("language", "language", "Output language differs from configured language.")
    for i, skill in enumerate(resume.skills):
        if skill not in source.skills:
            add("unsupported_skill", f"skills.{i}", "Skill is absent from the curated source skills.")
    if len(resume.skills) != len(set(resume.skills)):
        add("duplicate_skill", "skills", "Duplicate skills.")
    selected = [e.experience_id for e in resume.experiences]
    if len(selected) != len(set(selected)):
        add("duplicate_experience", "experiences", "Duplicate experience selection.")

    def check(claim, path, employer=None):
        refs = [evidence.get(ref) for ref in claim.source_ids]
        if any(ref is None for ref in refs):
            add("unknown_evidence", path, "Every source ID must resolve to an achievement.")
            return
        if employer and any(eid != employer for eid, _ in refs):
            add("wrong_experience", path, "Evidence belongs to a different experience.")
        texts = [a.text for _, a in refs]
        # Do not combine separate metrics into an invented aggregate.
        output_metrics = metrics(claim.text)
        if not any(not (output_metrics - metrics(t)) for t in texts):
            add("unsupported_metric", path, "Numbers are not supported by a single cited achievement.")
        if employer and any(metrics(t) - output_metrics for t in texts):
            add("lost_metric", path, "Preserve quantified achievements in selected evidence.")
        if any(not a.verified for _, a in refs):
            add("unverified_source", path, "Confirm original evidence before use.", "review")
        if claim.text not in texts:
            add("changed_claim", path,
                "Verify skills, seniority, scope, causality and metrics against cited evidence; "
                "paraphrases and translations cannot be proven automatically.", "review")

    for i, claim in enumerate(resume.summary):
        check(claim, f"summary.{i}")
    used = set()
    for i, selection in enumerate(resume.experiences):
        if selection.experience_id not in employers:
            add("unknown_experience", f"experiences.{i}", "Experience is absent from source.")
        for j, claim in enumerate(selection.bullets):
            path = f"experiences.{i}.bullets.{j}"
            check(claim, path, selection.experience_id)
            for ref in claim.source_ids:
                if ref in used:
                    add("duplicate_evidence", path, "Do not repeat the same achievement.")
                used.add(ref)
    approved = []
    if review:
        allowed = {i.id for i in issues if i.severity == "review"}
        if review.input_digest != fingerprint:
            add("stale_review", "review", "Review does not match these source, resume and rules.")
        elif not set(review.approved_issue_ids) <= allowed:
            add("invalid_approval", "review", "Review contains unknown or non-reviewable issue IDs.")
        else:
            approved = review.approved_issue_ids
    return Report(input_digest=fingerprint, issues=issues, approved_issue_ids=approved)
