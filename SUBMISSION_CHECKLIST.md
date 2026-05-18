# Submission Checklist

## Required artifacts

- Source code
- `README.md`
- `APPROACH.md`
- `ERROR_HANDLING.md`
- `QA_REPORT.md`
- `GITHUB_EVIDENCE.md`
- Database scripts in `database/`
- Demo script and slide outline
- Tests

## Do not submit

- `.env`
- `venv/` or `.venv/`
- `__pycache__/`
- `.pytest_cache/`
- local screenshots
- logs
- OS metadata files

## Final commands

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pytest -q
python scripts/smoke_test.py
```

For WhatsApp:

```bash
python app.py
ngrok http 5050
```

Set the Twilio WhatsApp Sandbox incoming message webhook to:

```text
https://YOUR-NGROK-DOMAIN.ngrok-free.app/webhook
```

Use HTTP `POST`.

## GitHub readiness

- Use the submitter name `Anesuishe F, Chinhoyi` in the README or repository description.
- Commit only source, docs, tests, and database scripts.
- Keep secrets in `.env`, never in Git.
- Use a clear repository description: `WhatsApp NLP trading chatbot for ZMX/C-Trade challenge`.
- Add screenshots or a demo video link only if they are intentionally curated.
- Tag the final version, for example `submission-v1`.
- Update `GITHUB_EVIDENCE.md` with the final repository and release links.

## Proving GitHub usage

Minimum evidence:

- Public/private repository link accessible to judges.
- Commit history visible under the repository `Commits` tab.
- Final tag or release named `submission-v1`.
- Clean file tree with no secrets or virtual environment.

Stronger evidence:

- GitHub Issues matching the project tasks.
- A pull request from a polish branch into `main`.
- A release note summarizing features, tests, and limitations.
