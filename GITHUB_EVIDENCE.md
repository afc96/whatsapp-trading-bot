# GitHub Evidence Guide

Submitter: Anesuishe F, Chinhoyi

This file explains how reviewers can verify GitHub usage for the submission. It should be updated after the repository is pushed.

## Repository evidence

Add these links before final submission:

- Repository URL: `TODO`
- Final submission tag/release: `TODO`
- Demo video or screenshots, if requested: `TODO`

## What reviewers should see

The repository should show:

- A meaningful commit history instead of one anonymous upload.
- A clear `README.md` with setup and demo instructions.
- Source code, tests, docs, and database scripts committed.
- No `.env`, `venv/`, cache folders, logs, or generated local artifacts.
- A final release or tag named `submission-v1`.

## Recommended commit structure

Use small commits with messages like:

```text
docs: add challenge-aligned approach and setup guide
feat: implement WhatsApp NLP parsing and conversation flow
feat: add MSSQL-backed trading operations
feat: support voice-note transcription scaffold
test: cover NLP parsing and error handling
docs: add QA report and submission checklist
```

## Optional GitHub workflow proof

For a stronger process signal, create:

- Issues for the main work items:
  - NLP parser and entity extraction
  - MSSQL trading integration
  - Twilio webhook and voice support
  - Error handling and QA
- A pull request from `submission-polish` into `main`.
- A release named `submission-v1`.

## Commands

```bash
git init
git add .
git commit -m "feat: submit WhatsApp NLP trading chatbot"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
git tag -a submission-v1 -m "Final Innovation Hub submission"
git push origin submission-v1
```

After pushing, update the `TODO` links at the top of this file.
