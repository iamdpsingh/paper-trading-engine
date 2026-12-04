"""Long-only simulated broker with latency, shared quote capacity and exact ledgers."""

from datetime import datetime, timedelta
from decimal import ROUND_FLOOR, Decimal

from .common import digest, integer, num, obj, stamp, text
from .runtime import Runtime


def moment(v):
    return datetime.fromisoformat(stamp(v).replace("Z", "+00:00"))


class Paper(Runtime):
    COMPONENT = 48
    SHORT = "paper"
    INITIAL = {
        "config": None,
        "cash": "0",
        "positions": {},
        "orders": {},
        "fills": {},
        "connected": True,
        "kill": False,
        "last_tick": None,
    }
    OPTIONS = [
        "cash",
        "fee_bps",
        "slippage_bps",
        "latency_ms",
        "order",
        "quote",
        "connected",
        "reason",
        "order_id",
    ]

    def transition(self, state, c):
        action = c["action"]
        if action == "configure":
            obj(
                c,
                ["action", "id", "cash", "fee_bps", "slippage_bps", "latency_ms"],
                ["expected_revision"],
            )
            if state["config"] is not None:
                raise ValueError("Immutable broker configuration")
            state["cash"] = str(num(c["cash"], 0))
            state["config"] = {
                "fee_bps": str(num(c["fee_bps"], 0, 1000)),
                "slippage_bps": str(num(c["slippage_bps"], 0, 1000)),
                "latency_ms": integer(c["latency_ms"], 0, 60000),
            }
            return {"route": "simulation"}
        if state["config"] is None:
            raise ValueError("Broker configuration required")
        if action == "connection":
            obj(c, ["action", "id", "connected"], ["expected_revision"])
            if type(c["connected"]) is not bool:
                raise ValueError("Boolean connection required")
            state["connected"] = c["connected"]
            return {"connected": c["connected"]}
        if action == "kill":
            obj(c, ["action", "id", "reason"], ["expected_revision"])
            text(c["reason"])
            state["kill"] = True
            for order in state["orders"].values():
                if order["filled"] < order["quantity"]:
                    order["status"] = "cancelled"
            return {"kill": True}
        if action == "submit":
            obj(c, ["action", "id", "order"], ["expected_revision"])
            order = obj(c["order"], ["id", "symbol", "side", "quantity", "limit_price", "route"])
            identity = text(order["id"])
            text(order["symbol"])
            quantity = integer(order["quantity"], 1, 1000000)
            price = num(order["limit_price"], 0)
            if (
                order["route"] != "simulation"
                or order["side"] not in {"buy", "sell"}
                or price <= 0
                or not state["connected"]
                or state["kill"]
            ):
                raise ValueError("Connected un-killed simulation route required")
            if identity in state["orders"]:
                prior = state["orders"][identity]
                if prior["request"] != order:
                    raise ValueError("Immutable broker order conflict")
                return {"duplicate_order": True, "order_id": identity}
            state["orders"][identity] = {
                **order,
                "request": order,
                "filled": 0,
                "sequence": len(state["orders"]),
                "status": "pending",
                "submitted_at": self.now(),
                "eligible_at": stamp(
                    (
                        moment(self.now()) + timedelta(milliseconds=state["config"]["latency_ms"])
                    ).isoformat()
                ),
            }
            return {"order_id": identity, "eligible_at": state["orders"][identity]["eligible_at"]}
        if action == "cancel":
            obj(c, ["action", "id", "order_id", "reason"], ["expected_revision"])
            text(c["reason"])
            order = state["orders"][c["order_id"]]
            if order["status"] != "filled":
                order["status"] = "cancelled"
            return {"status": order["status"]}
        obj(c, ["action", "id", "quote"], ["expected_revision"])
        if action != "tick":
            raise ValueError("Unsupported paper action")
        q = obj(
            c["quote"],
            ["symbol", "bid", "ask", "bid_size", "ask_size", "timestamp", "available_at"],
        )
        symbol = text(q["symbol"])
        bid, ask = num(q["bid"], 0), num(q["ask"], 0)
        ts = stamp(q["timestamp"])
        available = stamp(q["available_at"])
        if (
            bid <= 0
            or ask < bid
            or available < ts
            or not 0 <= (moment(self.now()) - moment(available)).total_seconds() <= 5
            or state["last_tick"] is not None
            and ts <= state["last_tick"]
        ):
            raise ValueError("Fresh increasing uncrossed quote required")
        capacity = {
            "buy": integer(q["ask_size"], 0, 1000000),
            "sell": integer(q["bid_size"], 0, 1000000),
        }
        state["last_tick"] = ts
        new = []
        if state["connected"] and not state["kill"]:
            for identity, order in sorted(
                state["orders"].items(), key=lambda pair: pair[1]["sequence"]
            ):
                if (
                    order["symbol"] != symbol
                    or order["status"] in {"filled", "cancelled"}
                    or ts < order["eligible_at"]
                ):
                    continue
                side = order["side"]
                price = (ask if side == "buy" else bid) * (
                    1
                    + Decimal(state["config"]["slippage_bps"])
                    / 10000
                    * (1 if side == "buy" else -1)
                )
                if (
                    side == "buy"
                    and price > Decimal(order["limit_price"])
                    or side == "sell"
                    and price < Decimal(order["limit_price"])
                ):
                    continue
                quantity = min(order["quantity"] - order["filled"], capacity[side])
                rate = Decimal(state["config"]["fee_bps"]) / 10000
                if side == "buy":
                    quantity = min(
                        quantity,
                        int(
                            (Decimal(state["cash"]) / (price * (1 + rate))).to_integral_value(
                                rounding=ROUND_FLOOR
                            )
                        ),
                    )
                else:
                    quantity = min(quantity, state["positions"].get(symbol, 0))
                if quantity <= 0:
                    continue
                fee = quantity * price * rate
                sign = 1 if side == "buy" else -1
                state["cash"] = str(Decimal(state["cash"]) - sign * quantity * price - fee)
                state["positions"][symbol] = state["positions"].get(symbol, 0) + sign * quantity
                capacity[side] -= quantity
                order["filled"] += quantity
                order["status"] = "filled" if order["filled"] == order["quantity"] else "partial"
                fill_id = f"{identity}:{order['filled']}"
                if len(fill_id) > 256:
                    fill_id = "fill-sha256:" + digest(
                        {"order_id": identity, "cumulative_quantity": order["filled"]}
                    )
                fill = {
                    "id": fill_id,
                    "order_id": identity,
                    "quantity": quantity,
                    "price": str(price),
                    "fee": str(fee),
                    "timestamp": ts,
                }
                state["fills"][fill_id] = fill
                new.append(fill)
        return {"fills": new, "cash": state["cash"], "positions": state["positions"]}


def analyze(request):
    return Paper().handle(request)
