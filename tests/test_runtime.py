import pytest

from platform_paper.runtime import Runtime


class Counter(Runtime):
    COMPONENT = 48
    SHORT = "runtime_test"
    INITIAL = {"count": 0}
    OPTIONS = ["delta"]
    PRINCIPALS = {"owner", "worker"}

    def transition(self, state, c):
        state["count"] += c["delta"]
        return {"count": state["count"]}


def test_principal_bound_receipts_and_authorize_before_replay(tmp_path, clock):
    values, now = clock
    root = tmp_path / "state"
    s = Counter(root, now)
    command = {"action": "add", "id": "one", "delta": 1}
    assert s.handle(command)["result"]["count"] == 1
    assert Counter(root, now).handle(command)["duplicate"]
    with pytest.raises(ValueError):
        Counter(root, now, principal="worker").handle(command)
    with pytest.raises(ValueError):
        Counter(root, now, principal="intruder").handle(command)
    assert s.handle({"action": "snapshot"})["state"]["count"] == 1
    with pytest.raises(ValueError):
        s.handle({"action": "snapshot", "delta": 1})
    assert s.now() == "2026-12-04T12:00:00.000000Z"


def test_environment_root_and_actual_clock(tmp_path, monkeypatch):
    monkeypatch.setenv("RUNTIME_TEST_ROOT", str(tmp_path / "env"))
    monkeypatch.setenv("RUNTIME_TEST_PRINCIPAL", "owner")
    s = Counter()
    assert s.now().endswith("Z") and s.handle({"action": "snapshot"})["revision"] == 0
