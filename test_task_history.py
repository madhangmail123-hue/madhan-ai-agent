
import json

import pytest

from app import task_history


@pytest.fixture
def isolated_history(monkeypatch, tmp_path):
    """Use temporary storage so real task history is untouched."""

    data_dir = tmp_path / "data"
    history_path = data_dir / "task_history.jsonl"

    monkeypatch.setattr(task_history, "DATA_DIR", data_dir)
    monkeypatch.setattr(task_history, "HISTORY_PATH", history_path)

    return history_path


def test_log_event_saves_history(isolated_history):
    task_history.log_event(
        task_id="test-001",
        status="SUCCESS",
        message="Test completed.",
        details={"submission_performed": False},
    )

    events = task_history.read_history()

    assert len(events) == 1
    assert events[0]["task_id"] == "test-001"
    assert events[0]["status"] == "SUCCESS"
    assert events[0]["details"]["submission_performed"] is False

    print("PASS: Task history saved successfully")


def test_history_returns_newest_first(isolated_history):
    task_history.log_event("task-001", "STARTED", "First task")
    task_history.log_event("task-002", "SUCCESS", "Second task")
    task_history.log_event("task-003", "FAILED", "Third task")

    events = task_history.read_history()

    assert len(events) == 3
    assert events[0]["task_id"] == "task-003"
    assert events[1]["task_id"] == "task-002"
    assert events[2]["task_id"] == "task-001"

    print("PASS: History returned newest first")


def test_history_respects_limit(isolated_history):
    task_history.log_event("task-001", "STARTED", "First task")
    task_history.log_event("task-002", "SUCCESS", "Second task")
    task_history.log_event("task-003", "FAILED", "Third task")

    events = task_history.read_history(limit=2)

    assert len(events) == 2
    assert events[0]["task_id"] == "task-003"
    assert events[1]["task_id"] == "task-002"

    print("PASS: History limit works correctly")


def test_missing_history_returns_empty_list(isolated_history):
    events = task_history.read_history()

    assert events == []

    print("PASS: Missing history returns empty list")


def test_invalid_limit_raises_error(isolated_history):
    with pytest.raises(ValueError):
        task_history.read_history(limit=0)

    print("PASS: Invalid history limit rejected")


def test_corrupted_history_line_is_skipped(isolated_history):
    task_history.log_event("task-001", "SUCCESS", "First task")

    with open(isolated_history, "a", encoding="utf-8") as file:
        file.write("INVALID JSON DATA\n")

    task_history.log_event("task-002", "SUCCESS", "Second task")

    events = task_history.read_history(limit=3)

    assert len(events) == 2
    assert events[0]["task_id"] == "task-002"
    assert events[1]["task_id"] == "task-001"

    print("PASS: Corrupted history line skipped")


def test_event_contains_timestamp(isolated_history):
    task_history.log_event(
        "task-001",
        "SUCCESS",
        "Timestamp test",
    )

    events = task_history.read_history()

    assert "timestamp_utc" in events[0]
    assert events[0]["timestamp_utc"]

    print("PASS: UTC timestamp recorded")
