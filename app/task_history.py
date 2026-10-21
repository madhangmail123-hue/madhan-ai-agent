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