"""run.py runs each conversation once and stops the batch on the first failure."""

import pytest

from experiments.gated_auth import run
from tau2.data_model.simulation import TerminationReason
from tau2.runner import batch
from tau2.runner.progress import run_with_retry
from tau2.utils.errors import NonRetryableError


class Task:
    id = "2"


def test_the_runner_uses_the_patched_function():
    assert batch.run_with_retry is run.run_once_or_stop


def test_a_failing_conversation_runs_once_then_stops_the_batch(monkeypatch):
    monkeypatch.setattr(run, "_run_with_retry", run_with_retry)
    calls = []

    def fails():
        calls.append(1)
        raise RuntimeError("grader down")

    with pytest.raises(NonRetryableError, match="grader down"):
        run.run_once_or_stop(
            fails, Task(), 0, 1, max_retries=3, retry_delay=0, console_display=False
        )
    assert calls == [1]  # max_retries=3 from the caller is overridden to 0


def test_a_good_conversation_passes_through(monkeypatch):
    class Sim:
        termination_reason = TerminationReason.USER_STOP

    monkeypatch.setattr(run, "_run_with_retry", lambda *a, **k: Sim)
    assert run.run_once_or_stop() is Sim
