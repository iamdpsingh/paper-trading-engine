"""Host-trusted state machine wrapper; no CLI-supplied clock or principal."""

import os
from datetime import UTC, datetime

from .common import obj, precision, stamp
from .store import Store


class Runtime:
    COMPONENT = 0
    SHORT = ""
    INITIAL = {}
    PRINCIPALS = {"owner"}
    OPTIONS = []

    def __init__(self, root=None, clock=None, principal=None):
        self.clock = clock or (lambda: datetime.now(UTC))
        self.principal = principal or os.environ.get(self.SHORT.upper() + "_PRINCIPAL", "owner")
        self.store = Store(
            root or os.environ.get(self.SHORT.upper() + "_ROOT", ".local/" + self.SHORT),
            self.COMPONENT,
            self.INITIAL,
        )

    def now(self):
        return stamp(self.clock().isoformat())

    def authorize(self, request):
        if self.principal not in self.PRINCIPALS:
            raise ValueError("Principal not authorized")

    @precision
    def handle(self, request):
        obj(request, ["action"], ["id", "expected_revision", *self.OPTIONS])
        self.authorize(request)
        if request["action"] == "snapshot":
            obj(request, ["action"])
            return self.store.snapshot()
        # Bind every retained receipt to its host-authorized principal before lookup.
        command = {**request, "_principal": self.principal}
        return self.store.apply(
            command,
            lambda state, c: self.transition(
                state, {k: v for k, v in c.items() if k != "_principal"}
            ),
        )
