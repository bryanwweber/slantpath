"""Check a dual-tagged wheel with cibuildwheel's abi3audit installation."""

import json
import subprocess
import sys
from pathlib import Path


def main(wheel: Path) -> None:
    if "-cp315-abi3.abi3t-" not in wheel.name:
        raise SystemExit(f"Expected a CPython 3.15 dual-ABI wheel, got {wheel}")
    audit = subprocess.run(
        ["abi3audit", "--report", str(wheel)], stdout=subprocess.PIPE
    )
    (spec,) = json.loads(audit.stdout)["specs"].values()
    (extension,) = spec["wheel"]
    result = extension["result"]
    # Track https://github.com/pypa/abi3audit/issues/215 and
    # https://github.com/pypa/abi3audit/pull/233 for removal.
    # abi3audit 0.0.26 flags our own PEP 793 export as an imported Python
    # symbol. Keep checking every other symbol and the minimum ABI version.
    symbols = set(result["non_abi3_symbols"])
    if audit.returncode and not (
        audit.returncode == 1 and symbols == {"PyModExport__core"}
    ):
        audit.check_returncode()
    unexpected = symbols - {"PyModExport__core"}
    if unexpected or not result["is_abi3_baseline_compatible"]:
        raise SystemExit(f"ABI audit failed for {wheel}: {result}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
