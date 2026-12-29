"""Run Zig and tell Ninja which source files can change the library."""

import subprocess
import sys
from pathlib import Path


def escape(path: Path) -> str:
    """Quote Make depfile metacharacters while keeping paths relative to Ninja."""
    return path.as_posix().replace("$", "$$").replace(" ", r"\ ").replace("#", r"\#")


def main() -> None:
    output, depfile, build_file, zig, *options = sys.argv[1:]
    subprocess.run([zig, "build", "--build-file", build_file, *options], check=True)

    # Track directory timestamps too, so adding a module refreshes the list.
    root = Path(build_file).parent / "src" / "zig"
    sources = [
        root,
        *sorted(p for p in root.rglob("*") if p.is_dir() or p.suffix == ".zig"),
    ]
    dependencies = " ".join(map(escape, sources))
    Path(depfile).write_text(
        f"{escape(Path(output))}: {dependencies}\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
