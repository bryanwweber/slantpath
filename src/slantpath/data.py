"""Manage local copies of the ITU-R data used by Slantpath."""

import hashlib
import os
import sys
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from ._manifest import DATASETS, Dataset

__all__ = ["download", "get_dir", "set_dir"]

_directory: Path | None = None


def get_dir() -> Path:
    """Return the data directory without creating it.

    `SLANTPATH_DATA` takes precedence over `set_dir()`. Otherwise use
    `slantpath-data` under the platform's user data directory.
    """
    override = os.environ.get("SLANTPATH_DATA")
    if override:
        return Path(override).expanduser().absolute()
    if _directory is not None:
        return _directory

    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or "~/AppData/Local").expanduser()
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser()
    return base / "slantpath-data"


def set_dir(path: str | os.PathLike[str] | None) -> None:
    """Set the data directory for this process, or pass None to reset it.

    Relative paths are resolved against the current working directory.
    Configure the directory before starting worker threads.
    """
    global _directory
    _directory = None if path is None else Path(path).expanduser().absolute()


def _verified(path: Path, dataset: Dataset) -> bool:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest() == dataset.sha256


def _ensure(dataset: Dataset) -> Path:
    """Return a verified local file, fetching only this dataset if needed."""
    path = get_dir() / dataset.filename
    if path.exists() and _verified(path, dataset):
        return path

    if os.environ.get("SLANTPATH_OFFLINE") == "1":
        raise RuntimeError(
            f"Missing or invalid {dataset.recommendation} data at {path}. "
            f"Copy {dataset.url} there or unset SLANTPATH_OFFLINE and run "
            "slantpath.data.download()."
        )

    # Stage beside the destination so a failed transfer never publishes
    # partial data. Close the file before replacing it, including on Windows.
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / dataset.filename
        with urlopen(dataset.url, timeout=30) as response, staged.open("wb") as output:
            copyfileobj(response, output)
        if not _verified(staged, dataset):
            raise RuntimeError(
                f"SHA-256 mismatch for {dataset.recommendation} from {dataset.url}"
            )
        staged.replace(path)
    return path


def download() -> None:
    """Prepare all supported ITU-R datasets for offline use.

    Reuse verified files in `get_dir()`. Fetch missing or corrupt files
    unless `SLANTPATH_OFFLINE=1`, which only checks the local copies.

    Raises:
        RuntimeError: A download fails verification or a required file is
            missing or invalid in offline mode.
        OSError: A network or filesystem operation fails.
    """
    for dataset in DATASETS:
        _ensure(dataset)
