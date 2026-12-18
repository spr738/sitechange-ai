# SiteChange AI

Compare archived synthetic industrial surface images for the same asset and quantify candidate changes.

## Run locally

Requires Python 3.10+ and no third-party packages.

```bash
python server.py
```

Open http://127.0.0.1:8000. Use `--port 8002` if the port is already in use. Workflow history is stored in `data/runs.sqlite3`.

## Demo

1. Start the normal scenario and inspect the evidence, report and agent trace.
2. Run the temporary failure scenario to see a bounded retry.
3. Run the missing evidence scenario to see verification block approval.
4. Restore mock evidence, rerun and record a human review decision.

## Architecture

The coordinator executes named agents over checkpointed state in SQLite. Agents call named read-only mock tools. Each successful step saves its outputs. Temporary errors retry up to three attempts. Evidence validation blocks unsupported findings, and only validated runs can enter human review. The dashboard exposes the run history and event trace.

```text
Mock records -> Agent steps -> Evidence verifier -> Human review
                     |                 |
                 Tool trace       Block / repair
                     |
                 SQLite checkpoints + local dashboard
```

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/runs | List recent runs |
| GET | /api/runs/{id} | Read a run and trace |
| POST | /api/runs | Start with JSON `{"scenario":"normal"}` |
| POST | /api/runs/{id}/repair | Restore mock evidence and restart a blocked run |
| POST | /api/runs/{id}/review | Record `{"decision":"approved","note":"Reviewed"}` |

Scenarios are `normal`, `missing` and `transient`. Review decisions are `approved` or `rejected`.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Scope and limitations

This is a local prototype using deterministic agents and synthetic archived data. It does not call an LLM, connect to live equipment or control flights. The HTTP server binds to localhost and is intended for demonstration. Image differences, where used, can reflect alignment or lighting. All findings require independent human review. Production deployment would need authentication, concurrency controls, validated data, observability and operational testing.

