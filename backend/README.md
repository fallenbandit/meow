# MentorOS Alpha — Backend

FastAPI backend for the MentorOS assignment-aware supervised study product.

## Quick start

```bash
cd backend
pip install -e ".[dev]"
python -m backend.main        # starts on :8000
```

## Seed demo data

```bash
curl -X POST http://localhost:8000/api/v1/seed
```

## Run tests

```bash
cd backend
pytest
```
