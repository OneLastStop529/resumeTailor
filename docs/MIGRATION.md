# Migration from executable resumes

1. Create a fresh virtual environment and run `pip install -e '.[providers,dev,convert]'`.
2. Move private resumes, saved prompts/responses, cookies and generated artifacts
   under `private/` or outside the repository. Never commit real candidate data.
   Ignore rules do not untrack existing files. Review `git ls-files` and staged diffs;
   revoke exposed credentials if any were committed in your own history.
3. Stop running `generate_resume_*.py`. Do not import them to extract `DATA`.
   Copy source facts manually from your original resume into the structure of
   `tests/fixtures/source.json`; remove example IDs or preserve your existing IDs.
   `init-source` assigns missing IDs. Verify achievements explicitly; omission of
   `verified` means they need human review.
4. Set provider credentials in the environment. `--api-key`, Wibey configuration
   discovery and cookie files are no longer supported. LinkedIn uses `LINKEDIN_LI_AT`.
5. Replace the URL-based shell command with `resume-tailor generate --source ...
   --jd ... --agent ... --model ... --output ...`. Fetch/save the JD separately.
   `bin/generate_with_agent.py`, `bin/generate_resume_script.py` and the shell
   launcher forward to the new subcommand CLI. The script filename is historical;
   it generates JSON only. `bin/resume_validator.py` forwards to `validate`.
6. Validate the generated JSON. Fix hard errors; review uncertain claims through
   the separate review command. Pass the same custom rules on all commands.
7. Render into a new output directory. PDF defaults to one page; select fewer
   achievements on overflow. Verify DOCX in the target word processor.

The old `DATA`/tuple subsection structure and validator's regex-based BULLETS/
SUMMARY assumptions have been replaced by a single `Resume` schema used end to end.
There is no successful empty-bullet fallback, optional validation import, executable
response extractor or “force” flag to bypass evidence review.
