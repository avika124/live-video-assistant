"""Take a few files out of a huge tar archive on a web server without downloading it.

A tar archive is a chain of 512-byte headers, each followed by its file's bytes. With HTTP
range requests the headers can be read one at a time, skipping over the data, which gives
the position of every file in the archive for the price of one small request per file.
Any file can then be fetched by its byte range.

This matters for video benchmarks that ship as one multi-part archive of tens of
gigabytes: a free notebook has neither the disk nor the patience for all of it.

Only the standard library is used.
"""

from __future__ import annotations

import http.client
import io
import json
import tarfile
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

_USER_AGENT = "live-video-assistant"
_TRANSIENT_STATUS = {408, 425, 429, 500, 502, 503, 504}
_EXPIRED_STATUS = {401, 403, 404, 410}
_TRANSIENT_ERRORS = (
    urllib.error.URLError,
    http.client.HTTPException,
    TimeoutError,
    ConnectionError,
)


class RemoteReadError(RuntimeError):
    """A byte range could not be read after all retries."""


class HttpRangeFile:
    """One remote file, read by byte range.

    The first request may be redirected to a signed, short-lived address on a download
    server. That address is remembered and used directly, and looked up again when it
    stops working.
    """

    def __init__(
        self, url: str, *, timeout: float = 60.0, retries: int = 5, backoff: float = 0.5
    ) -> None:
        self.url = url
        self.timeout = timeout
        self.retries = retries
        self.backoff = backoff  # seconds before the first retry; doubles each time
        self._direct: str | None = None
        self._size: int | None = None

    @property
    def size(self) -> int:
        if self._size is None:
            self.read(0, 1)
        assert self._size is not None
        return self._size

    def _open(self, start: int, end: int) -> http.client.HTTPResponse:
        request = urllib.request.Request(
            self._direct or self.url,
            headers={"Range": f"bytes={start}-{end - 1}", "User-Agent": _USER_AGENT},
        )
        response = urllib.request.urlopen(request, timeout=self.timeout)
        if response.status != 206:
            response.close()
            raise RemoteReadError(f"{self.url}: the server ignored the byte range request")
        self._direct = response.geturl()
        total = (response.headers.get("Content-Range") or "").rpartition("/")[2]
        if total.isdigit():
            self._size = int(total)
        return response

    def iter_range(self, start: int, end: int, chunk_size: int = 1 << 20) -> Iterator[bytes]:
        """The bytes ``[start, end)`` in chunks, resuming after dropped connections."""
        position, failures = start, 0
        while position < end:
            try:
                response = self._open(position, end)
                with response:
                    while position < end:
                        chunk = response.read(min(chunk_size, end - position))
                        if not chunk:
                            raise http.client.IncompleteRead(b"", end - position)
                        position += len(chunk)
                        failures = 0
                        yield chunk
            except urllib.error.HTTPError as error:
                if error.code in _EXPIRED_STATUS and self._direct is not None:
                    self._direct = None  # the signed address expired: look it up again
                elif error.code not in _TRANSIENT_STATUS:
                    raise RemoteReadError(f"{self.url}: HTTP {error.code}") from error
                failures += 1
                self._pause(failures, f"HTTP {error.code}")
            except _TRANSIENT_ERRORS as error:
                failures += 1
                self._pause(failures, f"{type(error).__name__}: {error}")

    def _pause(self, failures: int, reason: str) -> None:
        if failures > self.retries:
            raise RemoteReadError(f"{self.url}: gave up after {failures} failures ({reason})")
        time.sleep(min(self.backoff * 2 ** (failures - 1), 20.0))

    def read(self, start: int, end: int) -> bytes:
        return b"".join(self.iter_range(start, end))


class ConcatFile:
    """Several remote files read as one, end to end (a split archive)."""

    def __init__(self, parts: Sequence[HttpRangeFile]) -> None:
        self.parts = list(parts)
        self._starts: list[int] | None = None

    def _layout(self) -> list[int]:
        if self._starts is None:
            starts, total = [], 0
            for part in self.parts:
                starts.append(total)
                total += part.size
            starts.append(total)
            self._starts = starts
        return self._starts

    @property
    def size(self) -> int:
        return self._layout()[-1]

    def iter_range(self, start: int, end: int, chunk_size: int = 1 << 20) -> Iterator[bytes]:
        starts = self._layout()
        end = min(end, starts[-1])
        for part, part_start, part_end in zip(self.parts, starts, starts[1:], strict=False):
            lo, hi = max(start, part_start), min(end, part_end)
            if lo < hi:
                yield from part.iter_range(lo - part_start, hi - part_start, chunk_size)

    def read(self, start: int, end: int) -> bytes:
        return b"".join(self.iter_range(start, end))


class _HeaderView(io.RawIOBase):
    """A seekable file over a remote source that fetches a small block per read.

    Made for ``tarfile``: reading an archive's headers touches a few hundred bytes at a
    time, far apart, so each read costs one small range request.
    """

    def __init__(self, source: ConcatFile, block: int = 2048) -> None:
        self._source = source
        self._block = block
        self._position = 0
        self._cache_start = 0
        self._cache = b""

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._position

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            self._position = offset
        elif whence == io.SEEK_CUR:
            self._position += offset
        else:
            self._position = self._source.size + offset
        return self._position

    def read(self, size: int = -1) -> bytes:
        total = self._source.size
        if size < 0:
            size = total - self._position
        end = min(self._position + size, total)
        if end <= self._position:
            return b""
        cache_end = self._cache_start + len(self._cache)
        if not (self._cache_start <= self._position and end <= cache_end):
            fetch_end = min(max(end, self._position + self._block), total)
            self._cache = self._source.read(self._position, fetch_end)
            self._cache_start = self._position
        offset = self._position - self._cache_start
        data = self._cache[offset : offset + (end - self._position)]
        self._position += len(data)
        return data


@dataclass(frozen=True)
class Member:
    """Where one file's bytes sit inside the archive."""

    name: str
    offset: int
    size: int


def index_archive(
    source: ConcatFile, progress: Callable[[int, str], None] | None = None
) -> list[Member]:
    """Read every header of a remote tar archive and return its regular files."""
    members: list[Member] = []
    with tarfile.open(fileobj=_HeaderView(source), mode="r:") as archive:  # type: ignore[call-overload]
        for count, info in enumerate(archive, 1):
            if info.isfile():
                members.append(Member(info.name, info.offset_data, info.size))
            if progress:
                progress(count, info.name)
    return members


def save_index(path: str | Path, members: Sequence[Member], source: dict[str, object]) -> None:
    payload = {"source": source, "members": [asdict(member) for member in members]}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(payload), encoding="utf-8")


def load_index(path: str | Path, source: dict[str, object]) -> list[Member] | None:
    """A saved index, or None when there is none or it describes a different archive."""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if payload.get("source") != source:
        return None
    return [Member(**member) for member in payload["members"]]


def fetch_member(source: ConcatFile, member: Member, destination: Path) -> int:
    """Download one file to ``destination``; return how many bytes had to be fetched.

    A complete file is left alone and a partial download is continued.
    """
    if destination.exists() and destination.stat().st_size == member.size:
        return 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")
    have = partial.stat().st_size if partial.exists() else 0
    if have > member.size:
        partial.unlink()
        have = 0
    fetched = 0
    with open(partial, "ab") as handle:
        for chunk in source.iter_range(member.offset + have, member.offset + member.size):
            handle.write(chunk)
            fetched += len(chunk)
    if partial.stat().st_size != member.size:
        raise RemoteReadError(f"{member.name}: got {partial.stat().st_size} of {member.size} bytes")
    partial.replace(destination)
    return fetched


def fetch_members(
    make_source: Callable[[], ConcatFile],
    jobs: Sequence[tuple[Member, Path]],
    *,
    workers: int = 4,
    progress: Callable[[int, int, int, int], None] | None = None,
) -> None:
    """Download many files, a few at a time.

    ``progress(done_files, total_files, done_bytes, total_bytes)`` is called after each file.
    Each worker gets its own source from ``make_source`` so connections are not shared.
    """
    total_bytes = sum(member.size for member, _ in jobs)
    lock = threading.Lock()
    state = {"files": 0, "bytes": 0}
    local = threading.local()

    def work(job: tuple[Member, Path]) -> None:
        if not hasattr(local, "source"):
            local.source = make_source()
        member, destination = job
        fetch_member(local.source, member, destination)
        with lock:
            state["files"] += 1
            state["bytes"] += member.size
            if progress:
                progress(state["files"], len(jobs), state["bytes"], total_bytes)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for _ in pool.map(work, jobs):
            pass
