"""Pinned ITU-R downloads. Checksums cover the complete files in the cache."""

from typing import NamedTuple


class Dataset(NamedTuple):
    recommendation: str
    filename: str
    url: str
    sha256: str
    members: tuple[str, ...]


P839 = Dataset(
    recommendation="P.839-4",
    filename="P.839-4-201309-I.zip",
    url="https://www.itu.int/dms_pubrec/itu-r/rec/p/R-REC-P.839-4-201309-I!!ZIP-E.zip",
    sha256="0e16ce47866ce3131ccfcd52a8a37877faa5323ceaf486f136e95c2d1ddeb611",
    members=("h0.txt", "Lat.txt", "Lon.txt"),
)

DATASETS = (P839,)
