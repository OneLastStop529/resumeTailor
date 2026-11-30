#!/usr/bin/env python3
"""Validate typed resume JSON. Executable legacy resumes are never imported."""
import sys
from resume_tailor.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["validate", *sys.argv[1:]]))
