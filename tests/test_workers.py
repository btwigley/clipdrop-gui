"""Batch worker tests: no overwrite of paid results, failures never strand the batch.

The workers' run() methods are called directly with the Clipdrop API stubbed,
so no key, network or window is needed.
"""

import os
import sys
from pathlib import Path

import pytest
import requests

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main  # noqa: E402
from PIL import Image  # noqa: E402


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(main.time, "sleep", lambda s: None)


def _image(path: Path) -> Path:
    Image.new("RGB", (8, 8), "white").save(path)
    return path


def _collect(worker):
    seen = {"done": [], "finished": []}
    worker.image_done.connect(lambda name, ok, msg: seen["done"].append((name, ok, msg)))
    worker.finished_all.connect(lambda s, f: seen["finished"].append((s, f)))
    return seen


def _rb_worker(images, out_dir):
    return main.RemoveBgWorker(images, out_dir, "test-key", "image/png", "png", None)


def _uc_worker(images, out_dir):
    return main.UncropWorker(images, 16, 9, out_dir, "test-key", None)


# ── OPEN_SOURCE-08: every paid result survives under its own name ─

def test_same_stem_inputs_and_an_occupied_folder_keep_every_result(tmp_path, monkeypatch):
    src = tmp_path / "src"
    src.mkdir()
    a = _image(src / "sample.jpg")
    b = _image(src / "sample.png")
    out = tmp_path / "out"
    out.mkdir()
    (out / "sample-transparent.png").write_bytes(b"from an earlier run")

    results = iter([b"result for jpg", b"result for png"])
    monkeypatch.setattr(main, "call_remove_bg_api", lambda *a, **k: (next(results), {"status_code": 200}))
    worker = _rb_worker([a, b], out)
    seen = _collect(worker)
    worker.run()

    assert seen["finished"] == [(2, 0)]
    contents = sorted(p.read_bytes() for p in out.iterdir())
    assert contents == [b"from an earlier run", b"result for jpg", b"result for png"]


def test_uncrop_same_stem_inputs_keep_every_result(tmp_path, monkeypatch):
    src = tmp_path / "src"
    src.mkdir()
    images = [_image(src / "sample.jpg"), _image(src / "sample.png")]
    out = tmp_path / "out"
    results = iter([b"one", b"two"])
    monkeypatch.setattr(main, "call_uncrop_api", lambda *a, **k: (next(results), {"status_code": 200}))
    worker = _uc_worker(images, out)
    seen = _collect(worker)
    worker.run()

    assert seen["finished"] == [(2, 0)]
    assert sorted(p.read_bytes() for p in out.iterdir()) == [b"one", b"two"]


def test_reserved_name_is_released_when_the_api_fails(tmp_path, monkeypatch):
    img = _image(tmp_path / "photo.jpg")
    out = tmp_path / "out"
    monkeypatch.setattr(main, "call_remove_bg_api",
                        lambda *a, **k: (None, {"status_code": 429, "error": "Too many requests"}))
    worker = _rb_worker([img], out)
    seen = _collect(worker)
    worker.run()
    assert seen["finished"] == [(0, 1)]
    assert list(out.iterdir()) == []


# ── OPEN_SOURCE-16: failures report and the batch always finishes ─

@pytest.mark.parametrize("error", [requests.Timeout("synthetic timeout"),
                                   requests.ConnectionError("synthetic connection failure")])
@pytest.mark.parametrize("make_worker,api", [(_rb_worker, "call_remove_bg_api"),
                                             (_uc_worker, "call_uncrop_api")])
def test_network_failure_reports_and_continues(tmp_path, monkeypatch, error, make_worker, api):
    first = _image(tmp_path / "first.jpg")
    second = _image(tmp_path / "second.jpg")
    calls = []

    def fake(path, *a, **k):
        calls.append(path.name)
        if path.name == "first.jpg":
            raise error
        return b"ok", {"status_code": 200}

    monkeypatch.setattr(main, api, fake)
    worker = make_worker([first, second], tmp_path / "out")
    seen = _collect(worker)
    worker.run()

    assert calls == ["first.jpg", "second.jpg"]
    assert seen["finished"] == [(1, 1)]
    assert [ok for _, ok, _ in seen["done"]] == [False, True]


def test_write_failure_reports_and_finishes_once(tmp_path, monkeypatch):
    img = _image(tmp_path / "photo.jpg")
    monkeypatch.setattr(main, "call_remove_bg_api", lambda *a, **k: (b"ok", {"status_code": 200}))

    write_bytes = Path.write_bytes

    def broken_write(self, data):
        write_bytes(self, data[:1])
        raise OSError("synthetic disk full")

    monkeypatch.setattr(Path, "write_bytes", broken_write)
    worker = _rb_worker([img], tmp_path / "out")
    seen = _collect(worker)
    worker.run()
    assert seen["finished"] == [(0, 1)]
    assert seen["done"][0][1] is False
    assert list((tmp_path / "out").iterdir()) == []
