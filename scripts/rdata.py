"""Read selected rows of one data frame from an .RData file without loading it all.

The Tennessee Eastman frames have up to 9.6 million rows, too big to hold in memory on a
laptop. R stores a data frame column by column, so this streams the file and keeps only
the wanted rows of each column.
"""

import gzip
import lzma
import struct
from collections.abc import Callable
from pathlib import Path

import numpy as np

CHUNK_ROWS = 500_000
TYPES = {13: ">i4", 14: ">f8"}


def _open(path: Path):
    magic = path.open("rb").read(6)
    if magic.startswith(b"\x1f\x8b"):
        return gzip.open(path, "rb")
    if magic.startswith(b"\xfd7zXZ"):
        return lzma.open(path, "rb")
    return path.open("rb")


class _Stream:
    def __init__(self, handle):
        self.handle = handle

    def read(self, size: int) -> bytes:
        data = self.handle.read(size)
        if len(data) != size:
            raise ValueError("file ends early")
        return data

    def int(self) -> int:
        return struct.unpack(">i", self.read(4))[0]


def read_frame(path: Path, keep: Callable[[np.ndarray, np.ndarray], np.ndarray]) -> np.ndarray:
    """Return the kept rows as a float32 array, one column per data frame column.

    `keep` gets the first two columns (fault number and simulation run) and returns a mask.
    """
    with _open(Path(path)) as handle:
        stream = _Stream(handle)
        if stream.read(5) not in (b"RDX2\n", b"RDX3\n") or stream.read(2) != b"X\n":
            raise ValueError("not an XDR .RData file")
        version = stream.int()
        stream.read(8)
        if version == 3:
            stream.read(stream.int())
        stream.int()  # the pairlist holding the saved object
        stream.int()  # its name: a symbol, then the characters
        stream.int()
        stream.read(stream.int())
        if stream.int() & 255 != 19:
            raise ValueError("expected a data frame")

        columns, first_two, mask = [], [], None
        for position in range(stream.int()):
            dtype = TYPES[stream.int() & 255]
            rows = stream.int()
            width = int(dtype[-1])
            parts, offset = [], 0
            while offset < rows:
                count = min(CHUNK_ROWS, rows - offset)
                chunk = np.frombuffer(stream.read(count * width), dtype=dtype)
                if position >= 2:
                    chunk = chunk[mask[offset : offset + count]]
                parts.append(chunk.astype(np.float32))
                offset += count
            column = np.concatenate(parts)
            if position < 2:
                first_two.append(column)
                if position == 1:
                    mask = keep(*first_two)
                    columns = [c[mask] for c in first_two]
            else:
                columns.append(column)
        return np.column_stack(columns)
