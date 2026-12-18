"""Pulling single files out of a split tar archive on a web server."""

from __future__ import annotations

import io
import os
import tarfile

import pytest

from lva.bench.remote_tar import (
    ConcatFile,
    HttpRangeFile,
    RemoteReadError,
    fetch_member,
    fetch_members,
    index_archive,
    load_index,
    save_index,
)


@pytest.fixture
def archive(file_server):
    """A tar of five files, cut into three parts at awkward places, on the local server."""
    contents = {
        "./src/a/one.bin": os.urandom(5000),
        "./src/a/two.bin": os.urandom(1),
        "./src/b/" + "long-name-" * 12 + ".bin": os.urandom(3333),  # needs a long-name record
        "./src/b/empty.bin": b"",
        "./src/c/last.bin": os.urandom(70000),
    }
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.GNU_FORMAT) as tar:
        directory = tarfile.TarInfo("./src")
        directory.type = tarfile.DIRTYPE
        tar.addfile(directory)
        for name, data in contents.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    blob = buffer.getvalue()
    cuts = [0, 777, 6001, len(blob)]  # inside a header, and inside a file's bytes
    for n in range(3):
        file_server.files[f"part{n}"] = blob[cuts[n] : cuts[n + 1]]

    def source(kind: str = "files", **options) -> ConcatFile:
        return ConcatFile(
            [HttpRangeFile(file_server.url(f"part{n}", kind), **options) for n in range(3)]
        )

    return contents, blob, source


def test_parts_read_as_one_file(archive):
    _, blob, source = archive
    whole = source()
    assert whole.size == len(blob)
    assert whole.read(0, len(blob)) == blob
    assert whole.read(700, 6100) == blob[700:6100]  # spans all three parts
    assert whole.read(len(blob) - 10, len(blob) + 500) == blob[-10:]


def test_index_finds_every_file_with_few_requests(archive, file_server):
    contents, blob, source = archive
    seen = []
    members = index_archive(source(), lambda count, name: seen.append(name))
    assert {m.name: m.size for m in members} == {name: len(data) for name, data in contents.items()}
    for member in members:
        assert blob[member.offset : member.offset + member.size] == contents[member.name]
    assert "./src" in seen  # folders are reported but are not files
    assert len(file_server.requests) < 40  # headers only, never the 70 kB of data


def test_fetch_writes_exact_bytes_and_skips_what_is_there(archive, tmp_path, file_server):
    contents, _, source = archive
    members = {m.name: m for m in index_archive(source())}
    jobs = [(members[name], tmp_path / name.removeprefix("./")) for name in contents]
    reports = []
    fetch_members(source, jobs, workers=3, progress=lambda *numbers: reports.append(numbers))
    for name, data in contents.items():
        assert (tmp_path / name.removeprefix("./")).read_bytes() == data
    assert reports[-1][:2] == (5, 5) and reports[-1][2] == reports[-1][3]
    before = len(file_server.requests)
    fetch_members(source, jobs)
    assert len(file_server.requests) == before  # nothing fetched twice


def test_a_partial_download_is_continued(archive, tmp_path):
    contents, _, source = archive
    name = "./src/c/last.bin"
    member = next(m for m in index_archive(source()) if m.name == name)
    target = tmp_path / "last.bin"
    (tmp_path / "last.bin.part").write_bytes(contents[name][:12345])
    assert fetch_member(source(), member, target) == len(contents[name]) - 12345
    assert target.read_bytes() == contents[name]
    assert not (tmp_path / "last.bin.part").exists()


def test_dropped_connections_and_server_errors_are_retried(archive, file_server):
    _, blob, source = archive
    whole = source(retries=4, backoff=0.01)
    assert whole.size == len(blob)
    file_server.cut_next = 2  # two replies stop half way
    file_server.fail_next = [503]
    assert whole.read(6500, 60000) == blob[6500:60000]


def test_an_expired_signed_address_is_looked_up_again(archive, file_server):
    _, blob, source = archive
    whole = source("redirect")
    assert whole.read(0, 100) == blob[:100]
    assert whole.parts[0]._direct.endswith("/signed/1/part0")
    file_server.valid_token = 2  # every address handed out so far stops working
    assert whole.read(100, 7000) == blob[100:7000]
    assert whole.parts[0]._direct.endswith("/signed/2/part0")


def test_failures_that_cannot_be_fixed_are_reported(file_server):
    file_server.files["x"] = b"0123456789"
    missing = HttpRangeFile(file_server.url("nothing-here"), retries=1, backoff=0.01)
    with pytest.raises(RemoteReadError):
        missing.read(0, 4)
    file_server.ignore_ranges = True
    with pytest.raises(RemoteReadError):
        HttpRangeFile(file_server.url("x")).read(2, 4)
    file_server.ignore_ranges = False
    file_server.fail_next = [500] * 5
    with pytest.raises(RemoteReadError):
        HttpRangeFile(file_server.url("x"), retries=1, backoff=0.01).read(0, 4)


def test_a_saved_index_is_only_reused_for_the_same_archive(archive, tmp_path):
    _, _, source = archive
    members = index_archive(source())
    path = tmp_path / "index.json"
    save_index(path, members, {"revision": "abc"})
    assert load_index(path, {"revision": "abc"}) == members
    assert load_index(path, {"revision": "other"}) is None
    assert load_index(tmp_path / "none.json", {"revision": "abc"}) is None
