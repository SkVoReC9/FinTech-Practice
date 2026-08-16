# FinTech QA Practice

Educational API stand for QA mentoring: consumer credit and micro loans.

## Quick start

```bash
poetry install
poetry run uvicorn src.main:app --host 0.0.0.0 --port 8080 --reload
```

Open `http://localhost:8080/docs`.

Tests:

```bash
poetry run pytest
```

See [DOCS.MD](DOCS.MD) for API spec and [RELEASE.MD](RELEASE.MD) for QA impact.
