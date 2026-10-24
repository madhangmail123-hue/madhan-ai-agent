import json
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

HISTORY_PATH = DATA_DIR / "task_history.jsonl"


def log_event(
    task_id: str,
    status: str,
    message: str,
    details: dict | None = None,
) -> Path:
    """Save one task event to the JSONL history file."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    event = {
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "task_id": task_id,
        "status": status,
        "message": message,
        "details": details or {},
    }

    with open(
        HISTORY_PATH,
        "a",
        encoding="utf-8",
    ) as file:
        file.write(
            json.dumps(event, ensure_ascii=False) + "\n"
        )

    return HISTORY_PATH


def read_history(limit: int = 20) -> list[dict]:
    """Read the latest task events, newest first."""

    if limit < 1:
        raise ValueError("limit must be at least 1")

    if not HISTORY_PATH.exists():
        return []

    with open(
        HISTORY_PATH,
        "r",
        encoding="utf-8",
    ) as file:
        lines = file.readlines()

    events = []

    for line in lines[-limit:]:
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    return list(reversed(events))


if __name__ == "__main__":
    saved_path = log_event(
        task_id="history-test-001",
        status="SUCCESS",
        message="Task history test completed.",
        details={
            "task": "Task history test",
            "browser_execution_performed": False,
            "submission_performed": False,
        },
    )

    print("Event saved successfully.")
    print("History file:", saved_path)
    print("Latest events:")
    print(json.dumps(read_history(), indent=2))