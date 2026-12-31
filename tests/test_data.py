"""Runtime data provisioning without network access or local ITU files."""

import csv
import hashlib
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest

import slantpath as sp
from slantpath._manifest import P839

ARCHIVE = b"test archive"


def test_manifest_matches_catalog() -> None:
    catalog = Path(__file__).resolve().parents[1] / "itu-r"
    if not catalog.is_dir():
        pytest.skip("The source distribution excludes the ITU-R reference collection")
    name = f"data/{P839.filename}"
    with (catalog / "SOURCES.tsv").open(encoding="utf-8") as sources:
        rows = csv.DictReader(sources, delimiter="\t")
        assert next(row["url"] for row in rows if row["path"] == name) == P839.url
    hashes = (catalog / "SHA256SUMS").read_text(encoding="utf-8")
    assert f"{P839.sha256}  {name}" in hashes.splitlines()


@pytest.mark.parametrize(
    ("platform", "suffix"),
    [
        ("linux", ".local/share"),
        ("darwin", "Library/Application Support"),
        ("win32", "AppData/Local"),
    ],
)
def test_platform_default(
    monkeypatch: pytest.MonkeyPatch, platform: str, suffix: str
) -> None:
    monkeypatch.delenv("SLANTPATH_DATA", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(Path.home() / "AppData/Local"))
    monkeypatch.setattr(sys, "platform", platform)
    assert sp.data.get_dir() == Path.home() / suffix / "slantpath-data"


def test_directory_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SLANTPATH_DATA", raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    try:
        sp.data.set_dir("override")
        monkeypatch.chdir(tmp_path.parent)
        assert sp.data.get_dir() == tmp_path / "override"
        assert not sp.data.get_dir().exists()
        monkeypatch.setenv("SLANTPATH_DATA", str(tmp_path))
        assert sp.data.get_dir() == tmp_path
    finally:
        sp.data.set_dir(None)
    monkeypatch.delenv("SLANTPATH_DATA")
    assert sp.data.get_dir() == tmp_path / "slantpath-data"


@pytest.fixture
def cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "maps"
    monkeypatch.setenv("SLANTPATH_DATA", str(directory))
    monkeypatch.delenv("SLANTPATH_OFFLINE", raising=False)
    dataset = P839._replace(sha256=hashlib.sha256(ARCHIVE).hexdigest())
    monkeypatch.setattr(sp.data, "DATASETS", (dataset,))
    monkeypatch.setattr(sp.data, "urlopen", Mock(side_effect=AssertionError))
    return directory / P839.filename


def test_import_and_explicit_height_need_no_data(cache: Path) -> None:
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            """
import urllib.request
from unittest.mock import Mock
urllib.request.urlopen = Mock(side_effect=AssertionError)
import slantpath as sp
sp.rain_attenuation(20, 35, 45, -25, 0.5, 5, 30, 0.01)
""",
        ],
        check=True,
    )
    assert not cache.parent.exists()


def test_download_and_reuse(cache: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    request = Mock(return_value=BytesIO(ARCHIVE))
    monkeypatch.setattr(sp.data, "urlopen", request)
    sp.data.download()
    assert cache.read_bytes() == ARCHIVE
    sp.data.download()
    monkeypatch.setenv("SLANTPATH_OFFLINE", "1")
    sp.data.download()
    request.assert_called_once_with(P839.url, timeout=30)


@pytest.mark.parametrize("corrupt", [False, True])
def test_offline_error(
    cache: Path, monkeypatch: pytest.MonkeyPatch, corrupt: bool
) -> None:
    monkeypatch.setenv("SLANTPATH_OFFLINE", "1")
    if corrupt:
        cache.parent.mkdir()
        cache.write_bytes(b"bad")
    with pytest.raises(RuntimeError) as error:
        sp.data.download()
    assert str(cache) in str(error.value)
    assert P839.url in str(error.value)
    assert cache.parent.exists() == corrupt


def test_repair_only_after_verification(
    cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache.parent.mkdir()
    cache.write_bytes(b"bad")
    request = Mock(side_effect=[BytesIO(b"partial"), TimeoutError, BytesIO(ARCHIVE)])
    monkeypatch.setattr(sp.data, "urlopen", request)
    with pytest.raises(RuntimeError, match="SHA-256"):
        sp.data.download()
    with pytest.raises(TimeoutError):
        sp.data.download()
    assert list(cache.parent.iterdir()) == [cache]
    assert cache.read_bytes() == b"bad"
    sp.data.download()
    assert cache.read_bytes() == ARCHIVE
