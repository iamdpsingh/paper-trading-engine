from datetime import timedelta

from platform_paper.engine import Paper


def test_fill_identifier_is_bounded_for_a_maximum_length_order(example, tmp_path, clock):
    values, now = clock
    service = Paper(tmp_path / "paper", now)
    example["latency_ms"] = 0
    service.handle(example)
    order_id = "o" * 256
    service.handle(
        {
            "action": "submit",
            "id": "submit",
            "order": {
                "id": order_id,
                "symbol": "SYN",
                "side": "buy",
                "quantity": 1,
                "limit_price": "120",
                "route": "simulation",
            },
        }
    )
    values[0] += timedelta(milliseconds=1)
    receipt = service.handle(
        {
            "action": "tick",
            "id": "tick",
            "quote": {
                "symbol": "SYN",
                "bid": "100",
                "ask": "101",
                "bid_size": 1,
                "ask_size": 1,
                "timestamp": now().isoformat(),
                "available_at": now().isoformat(),
            },
        }
    )
    fill = receipt["result"]["fills"][0]
    assert fill["order_id"] == order_id
    assert len(fill["id"]) <= 256
