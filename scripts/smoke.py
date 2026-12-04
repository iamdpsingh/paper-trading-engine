import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="paper-smoke-") as directory:
        root = Path(directory)
        value = prepare(root)

        def call(body, status=0):
            path = root / "request.json"
            path.write_text(json.dumps(body))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "paper-trading-engine"),
                    "run",
                    "--file",
                    str(path),
                ],
                env=os.environ.copy(),
                capture_output=True,
                text=True,
                timeout=30,
            )  # noqa: S603 — fixed installed CLI and synthetic data, no shell
            assert result.returncode == status, result.stderr
            return json.loads(result.stdout) if status == 0 else result.stderr

        first = call(value)
        second = call(value)
        assert first["component_id"] == 48 and first["contract"] == "local-analysis-v1"
        result = first["result"]
        repeat = second["result"]
        if "duplicate" in result:
            assert repeat["duplicate"] and result["result"] == repeat["result"]
        else:
            assert result == repeat
        assert "must-not-leak" not in call({"private_secret": "must-not-leak"}, 2)
    print(
        "PASS: component 48 actual installed CLI, exact restart/reproduction and redacted failure; independent numerical/model cases are in the test suite"
    )


if __name__ == "__main__":
    main()
