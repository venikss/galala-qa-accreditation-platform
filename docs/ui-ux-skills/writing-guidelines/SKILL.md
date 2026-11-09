---
name: writing-guidelines
description: Review docs/prose for Writing Guidelines compliance. Use when asked to "review my docs", "check writing style", "audit prose", "review docs voice and tone", or "check this page against the writing handbook".
metadata:
  author: vercel
  version: "1.0.0"
  argument-hint: <file-or-pattern>
---

# Writing Guidelines

Review files for compliance with Writing Guidelines.

## How It Works

1. Read the guidelines from `rules.md` in this folder (offline copy)
2. Read the specified files (or prompt user for files/pattern)
3. Check against all rules in the fetched guidelines
4. Output findings in the terse `file:line` format

## Guidelines Source

A local copy of the rules is saved as `rules.md` next to this file (downloaded 2026-11-09). Use it instead of fetching. Original source, for refreshing the copy:

```
https://raw.githubusercontent.com/vercel-labs/writing-guidelines/main/command.md
```

`rules.md` contains all the rules and output format instructions.

## Usage

When a user provides a file or pattern argument:
1. Read guidelines from `rules.md` in this folder
2. Read the specified files
3. Apply all rules from the fetched guidelines
4. Output findings using the format specified in the guidelines

If no files specified, ask the user which files to review.
