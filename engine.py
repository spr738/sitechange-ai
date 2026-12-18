"""Checkpointed, bounded workflow execution for local review."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from typing import TypedDict


class RunState(TypedDict):
    id: str
    scenario: str
    status: str
    cursor: int
    data: dict
    events: list
    error: str


class TransientError(Exception):
    pass


class ValidationError(Exception):
    pass


class Store:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, state TEXT NOT NULL)")

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def save(self, state):
        with self.db() as db:
            db.execute("INSERT OR REPLACE INTO runs VALUES (?,?)", (state["id"], json.dumps(state)))

    def get(self, ident):
        with self.db() as db:
            row = db.execute("SELECT state FROM runs WHERE id=?", (ident,)).fetchone()
        if not row:
            raise KeyError("Run not found")
        return json.loads(row[0])

    def list(self):
        with self.db() as db:
            rows = db.execute("SELECT state FROM runs ORDER BY rowid DESC LIMIT 100").fetchall()
        return [json.loads(row[0]) for row in rows]


def event(state, agent, message, **extra):
    state["events"].append({"time": datetime.now(timezone.utc).isoformat(),
                            "agent": agent, "message": message, **extra})


class Tools:
    def __init__(self, state, agent):
        self.state, self.agent = state, agent

    def call(self, name, function, *args):
        event(self.state, self.agent, "Tool called", tool=name)
        return function(*args)


class Engine:
    def __init__(self, store, steps):
        self.store, self.steps = store, steps

    def create(self, scenario):
        if scenario not in ("normal", "missing", "transient"):
            raise ValueError("Unknown scenario")
        state: RunState = {"id": str(uuid4()), "scenario": scenario, "status": "running",
                           "cursor": 0, "data": {}, "events": [], "error": ""}
        event(state, "coordinator", "Run created")
        self.store.save(state)
        return self.execute(state)

    def execute(self, state):
        while state["cursor"] < len(self.steps):
            name, step = self.steps[state["cursor"]]
            for attempt in range(1, 4):
                try:
                    event(state, name, "Step started", attempt=attempt)
                    if state["scenario"] == "transient" and state["cursor"] == 0 and attempt == 1:
                        raise TransientError("Simulated temporary data service failure")
                    # Commit a step's data only after successful validation.
                    import copy
                    data = copy.deepcopy(state["data"])
                    step(data, Tools(state, name), state["scenario"])
                    state["data"] = data
                    state["cursor"] += 1
                    event(state, name, "Step completed")
                    self.store.save(state)
                    break
                except TransientError as exc:
                    event(state, name, str(exc), retry=attempt < 3)
                    if attempt == 3:
                        state["status"], state["error"] = "blocked", str(exc)
                        self.store.save(state)
                        return state
                except ValidationError as exc:
                    state["status"], state["error"] = "blocked", str(exc)
                    event(state, name, "Validation blocked", reason=str(exc))
                    self.store.save(state)
                    return state
        state["status"] = "pending_review"
        event(state, "review_gate", "Human review required")
        self.store.save(state)
        return state

    def repair(self, ident):
        state = self.store.get(ident)
        if state["status"] != "blocked":
            raise ValueError("Only blocked runs can be repaired")
        state.update(scenario="normal", cursor=0, data={}, error="", status="running")
        event(state, "coordinator", "Mock evidence restored; workflow restarted")
        self.store.save(state)
        return self.execute(state)

    def review(self, ident, decision, note):
        state = self.store.get(ident)
        if state["status"] != "pending_review":
            raise ValueError("Only validated reports can be reviewed")
        if decision not in ("approved", "rejected") or not isinstance(note, str) or len(note) > 1000:
            raise ValueError("Invalid decision or note")
        state["status"], state["review_note"] = decision, note
        event(state, "review_gate", "Human decision recorded", decision=decision)
        self.store.save(state)
        return state

