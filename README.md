Khadija - bscs23144

# StudySync Distributed Systems Assignment

This repo implements an optimistic locking fix for concurrent document edits (Problem 1).

## Quickstart

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the API:

```bash
uvicorn app.main:app --reload
```

4. Run the concurrency demo:

```bash
python scripts/concurrency_demo.py
```

## Notes

- Every API response includes the required `X-Student-ID: bscs23144` header via middleware.
- The demo sends two concurrent updates with the same version; one succeeds and the other returns HTTP 409.
