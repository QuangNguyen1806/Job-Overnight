import threading
import time

import pytest

from app.prompts.schema import AutofillResponse, FieldAnswer
from app.services import auto_fill_service
from app.services.auto_fill_service import AutoFillService


def fields(count):
    return [{"id": f"question_{i}", "label": f"Question {i}", "type": "text", "options": []} for i in range(count)]


def answer(chunk):
    return AutofillResponse(fields=[
        FieldAnswer(field_id=field["id"], answer="yes", status="autofill", reason="test") for field in chunk
    ])


@pytest.fixture
def fake_ai(monkeypatch):
    """Replaces the AI call: each batch sleeps `delay` seconds; `fail` and `slow` pick batches by first field id."""
    calls = {"running": 0, "most_at_once": 0, "fail": set(), "slow": set(), "delay": 0.3}
    lock = threading.Lock()

    def generate(profile, chunk):
        with lock:
            calls["running"] += 1
            calls["most_at_once"] = max(calls["most_at_once"], calls["running"])
        try:
            first = chunk[0]["id"]
            time.sleep(2 if first in calls["slow"] else calls["delay"])
            if first in calls["fail"]:
                raise RuntimeError("model unavailable")
            return answer(chunk)
        finally:
            with lock:
                calls["running"] -= 1

    monkeypatch.setattr(auto_fill_service, "generate_field_mapping", generate)
    return calls


def test_batches_run_at_the_same_time(fake_ai):
    started = time.monotonic()
    result = AutoFillService().mapFieldsWithAI({}, fields(36))  # 3 batches of 12
    # One after another this would take 3 x 0.3s; together it takes about one batch.
    assert time.monotonic() - started < 0.8
    assert [f.field_id for f in result.fields] == [f"question_{i}" for i in range(36)]


def test_no_more_than_four_batches_at_once(fake_ai):
    result = AutoFillService().mapFieldsWithAI({}, fields(12 * 7))
    assert fake_ai["most_at_once"] == auto_fill_service.AI_MAX_PARALLEL == 4
    assert len(result.fields) == 84


def test_a_failed_batch_leaves_only_its_fields_unanswered(fake_ai):
    fake_ai["fail"].add("question_12")  # the second batch
    result = AutoFillService().mapFieldsWithAI({}, fields(36))
    answered = {f.field_id for f in result.fields}
    assert len(answered) == 24
    assert "question_12" not in answered and "question_0" in answered and "question_24" in answered


def test_batches_past_the_deadline_are_dropped(fake_ai, monkeypatch):
    monkeypatch.setattr(auto_fill_service, "AI_DEADLINE_SECONDS", 0.6)
    fake_ai["slow"].add("question_0")  # the first batch takes 2s
    started = time.monotonic()
    result = AutoFillService().mapFieldsWithAI({}, fields(24))
    assert time.monotonic() - started < 1.5
    assert {f.field_id for f in result.fields} == {f"question_{i}" for i in range(12, 24)}
