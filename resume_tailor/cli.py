"""CLI: curate source → generate JSON → validate → review → render."""
import argparse
import sys
from importlib.resources import files
from pathlib import Path

from pydantic import ValidationError

from .io import parse, read, write
from .models import Resume, Review, Rules, Source, stable_id
from .providers import build_messages, generate
from .validation import validate


def assign_ids(raw):
    """Assign content-derived IDs only where absent. Existing IDs survive edits/reordering."""
    for experience in raw.get("experiences", []):
        experience.setdefault("id", stable_id("exp", experience["company"],
                                              experience["title"], experience["dates"]))
        for achievement in experience.get("achievements", []):
            achievement.setdefault("id", stable_id("ach", experience["id"], achievement["text"]))
    return Source.model_validate(raw)


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init-source", help="Assign IDs to human-curated source JSON")
    init.add_argument("--input", required=True)
    init.add_argument("--output", required=True)
    for command in ("generate", "validate", "review", "render"):
        sub = commands.add_parser(command)
        sub.add_argument("--source", required=True)
        sub.add_argument("--rules")
        if command == "generate":
            sub.add_argument("--jd", required=True)
            sub.add_argument("--agent", choices=["manual", "openai", "claude", "openrouter"],
                             default="manual")
            sub.add_argument("--model", help="Required for API providers")
            sub.add_argument("--output", required=True)
        else:
            sub.add_argument("--resume", required=True)
            if command == "review":
                sub.add_argument("--approve", action="append", required=True, help="Review issue ID")
                sub.add_argument("--reviewer", required=True)
                sub.add_argument("--rationale", required=True)
                sub.add_argument("--output", required=True)
            else:
                sub.add_argument("--review")
                sub.add_argument("--output", required=True,
                                 help="Report JSON path or new artifact directory")
    return root


def run(args):
    if args.command == "init-source":
        write(args.output, assign_ids(read(args.input)))
        return 0
    source = read(args.source, Source)
    rules = read(args.rules, Rules) if args.rules else Rules.model_validate(
        parse(files("resume_tailor").joinpath("default_rules.json").read_text(encoding="utf-8")))
    if args.command == "generate":
        with Path(args.jd).open(encoding="utf-8") as stream:
            jd = stream.read(60001)
        messages = build_messages(source, jd, rules)
        if args.agent == "manual":
            write(args.output, {"messages": messages})
            print("Prompt JSON written. Save only the model's JSON object, then run validate.")
        else:
            if not args.model:
                raise ValueError("--model is required for API providers")
            result = Resume.model_validate(parse(generate(args.agent, args.model, messages)))
            # Save a schema-checked draft, never automatically render or approve it.
            write(args.output, result)
            print("Draft JSON written. Run validate before review or rendering.")
        return 0
    resume = read(args.resume, Resume)
    review = read(args.review, Review) if getattr(args, "review", None) else None
    report = validate(source, resume, rules, review)
    if args.command == "validate":
        write(args.output, {**report.model_dump(), "ready": report.ready})
        print(f"Validation: {'ready' if report.ready else 'blocked'}; {len(report.issues)} findings")
        return 0 if report.ready else 2
    if args.command == "review":
        allowed = {i.id for i in report.issues if i.severity == "review"}
        if not set(args.approve) <= allowed:
            raise ValueError("Only current review issue IDs may be approved; errors cannot be waived")
        write(args.output, Review(input_digest=report.input_digest, reviewer=args.reviewer,
                                 rationale=args.rationale, approved_issue_ids=args.approve))
        return 0
    from .render import render
    pages = render(source, resume, rules, Path(args.output), review)
    write(Path(args.output) / "validation-report.json", {**report.model_dump(), "ready": report.ready,
          "pdf_pages": pages, "docx_pagination": "Verify in your target word processor"})
    print(f"Generated PDF ({pages} page(s)) and DOCX. Check DOCX pagination in your word processor.")
    return 0


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        return run(args)
    except ValidationError as error:
        # Never log rejected values: they may contain personal information.
        print("Schema validation failed: " + "; ".join(
            f"{'.'.join(map(str, e['loc']))}: {e['type']}" for e in error.errors()), file=sys.stderr)
    except (ValueError, OSError, RuntimeError, KeyError, RecursionError) as error:
        if isinstance(error, (OSError, KeyError)):
            print("Unable to read/write input or output; check paths and required source fields", file=sys.stderr)
        else:
            print(str(error), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
