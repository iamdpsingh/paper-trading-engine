from datetime import timedelta
from decimal import Decimal

import pytest

from platform_paper.engine import Paper


def order(identity="z", side="buy", quantity=2, price="120"):
    return {
        "id": identity,
        "symbol": "SYN",
        "side": side,
        "quantity": quantity,
        "limit_price": price,
        "route": "simulation",
    }


def tick(now, identity="tick", size=1):
    return {
        "action": "tick",
        "id": identity,
        "quote": {
            "symbol": "SYN",
            "bid": "109",
            "ask": "110",
            "bid_size": size,
            "ask_size": size,
            "timestamp": now().isoformat(),
            "available_at": now().isoformat(),
        },
    }


def test_latency_partial_fills_cash_inventory_restart_priority_and_retries(
    example, tmp_path, clock
):
    values, now = clock
    root = tmp_path / "state"
    s = Paper(root, now)
    s.handle(example)
    submit = {"action": "submit", "id": "submit", "order": order()}
    s.handle(submit)
    assert s.handle(tick(now))["result"]["fills"] == []
    s.handle({"action": "submit", "id": "second", "order": order("a")})
    values[0] += timedelta(milliseconds=200)
    s = Paper(root, now)
    first = s.handle(tick(now, "fill1"))["result"]
    assert first["fills"][0]["order_id"] == "z" and Decimal(first["cash"]) == Decimal("889.89")
    assert s.handle(tick(now, "fill1"))["duplicate"]
    assert s.handle({**submit, "id": "duplicate-order"})["result"]["duplicate_order"]
    values[0] += timedelta(milliseconds=100)
    second = s.handle(tick(now, "fill2"))["result"]
    assert second["fills"][0]["order_id"] == "z" and second["positions"]["SYN"] == 2
    s.handle({"action": "cancel", "id": "cancel-a", "order_id": "a", "reason": "unused"})
    s.handle({"action": "submit", "id": "sell", "order": order("sell", "sell", 2, "100")})
    values[0] += timedelta(milliseconds=200)
    sold = s.handle(tick(now, "sold", 2))["result"]
    assert sold["positions"]["SYN"] == 0 and Decimal(sold["cash"]) == Decimal("997.562")
    fees = sum(Decimal(f["fee"]) for f in s.store.snapshot()["state"]["fills"].values())
    assert Decimal(sold["cash"]) + fees == 998
    s.handle(
        {"action": "cancel", "id": "cancel-filled", "order_id": "sell", "reason": "already done"}
    )


def test_disconnect_kill_stale_slippage_limits_inventory_cash_and_conflicts(
    example, tmp_path, clock
):
    values, now = clock
    s = Paper(tmp_path / "state", now)
    with pytest.raises(ValueError):
        s.handle({"action": "submit", "id": "before", "order": order()})
    example["cash"] = "115"
    example["slippage_bps"] = "100"
    s.handle(example)
    with pytest.raises(ValueError):
        s.handle({**example, "id": "configure2"})
    s.handle({"action": "connection", "id": "off", "connected": False})
    with pytest.raises(ValueError):
        s.handle({"action": "submit", "id": "disconnected", "order": order()})
    assert not s.handle(tick(now, "disconnected-tick"))["result"]["fills"]
    s.handle({"action": "connection", "id": "on", "connected": True})
    with pytest.raises(ValueError):
        s.handle({"action": "connection", "id": "invalid", "connected": "yes"})
    for o in [order("live"), order("zero", price="0")]:
        if o["id"] == "live":
            o["route"] = "live"
        with pytest.raises(ValueError):
            s.handle({"action": "submit", "id": o["id"], "order": o})
    s.handle({"action": "submit", "id": "limited", "order": order("limited", price="110")})
    s.handle(
        {"action": "submit", "id": "noinventory", "order": order("noinventory", "sell", 2, "100")}
    )
    s.handle({"action": "submit", "id": "buy", "order": order()})
    with pytest.raises(ValueError):
        s.handle({"action": "submit", "id": "conflict", "order": order(quantity=1)})
    values[0] += timedelta(seconds=1)
    got = s.handle(tick(now, "slipped", 10))["result"]
    assert len(got["fills"]) == 1 and got["positions"]["SYN"] == 1
    values[0] += timedelta(seconds=1)
    s.handle(tick(now, "round2", 10))
    with pytest.raises(ValueError):
        s.handle(tick(now, "same-time", 10))
    stale = tick(now, "stale")
    stale["quote"]["available_at"] = "2020-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        s.handle(stale)
    s.handle({"action": "kill", "id": "kill", "reason": "stop"})
    with pytest.raises(ValueError):
        s.handle({"action": "submit", "id": "postkill", "order": order("new")})
    values[0] += timedelta(seconds=1)
    assert not s.handle(tick(now, "killed"))["result"]["fills"]
