import json
import platform
import tempfile
import time
from pathlib import Path

from demo_support import prepare

from platform_paper.engine import analyze


def main():
    with tempfile.TemporaryDirectory(prefix="paper-benchmark-") as directory:
        request = prepare(Path(directory))
        start = time.perf_counter()
        for _ in range(100):
            analyze(request)
        elapsed = (time.perf_counter() - start) * 1000
    result = {
        "component_id": 48,
        "operations": 100,
        "workload": "100 bounded synthetic example calls; stateful mutating requests measure exact receipt replay, snapshot examples measure local reads",
        "elapsed_ms": round(elapsed, 3),
        "budget_ms": 15000,
        "passed": elapsed < 15000,
        "environment": {
            "python": platform.python_version(),
            "system": platform.system(),
            "architecture": platform.machine(),
        },
    }
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit("Budget exceeded")


if __name__ == "__main__":
    main()
