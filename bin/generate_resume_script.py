#!/usr/bin/env python3
"""Compatibility entry point for the secure JSON CLI (see README for migration)."""
from resume_tailor.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
