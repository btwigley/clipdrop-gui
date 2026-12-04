import os
import sys
from pathlib import Path
from threading import Event

import pytest
from PIL import Image
from PySide6.QtTest import QTest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return main.QApplication.instance() or main.QApplication([])


@pytest.fixture
def batch(app, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "load_dotenv", lambda *_: None)
    monkeypatch.setenv("CLIPDROP_API_KEY", "offline-test-key")
    images = [tmp_path / name for name in ("first.png", "later.png", "replacement.png")]
    for image in images:
        Image.new("RGB", (8, 8), "white").save(image)
    entered = {"uc": Event(), "rb": Event()}
    release = {"uc": Event(), "rb": Event()}
    calls = {"uc": [], "rb": []}
    outputs = {tab: tmp_path / tab for tab in entered}

    def provider(tab):
        def response(image, *_args):
            calls[tab].append(image)
            entered[tab].set()
            if not release[tab].wait(10):
                raise RuntimeError("test never released its synthetic provider")
            return tab.encode(), {"status_code": 200}
        return response

    monkeypatch.setattr(main, "call_uncrop_api", provider("uc"))
    monkeypatch.setattr(main, "call_remove_bg_api", provider("rb"))
    window = main.MainWindow()
    window.show()
    app.processEvents()
    workers = []

    def start(tab):
        window.tabs.setCurrentIndex(0 if tab == "uc" else 1)
        getattr(window, f"_{tab}_set_images")(images[:2])
        getattr(window, f"{tab}_input_output").setText(str(outputs[tab]))
        getattr(window, f"{tab}_btn_process").click()
        worker = getattr(window, f"{tab}_worker")
        workers.append(worker)
        assert entered[tab].wait(5)
        return worker

    def finish(tab, worker):
        release[tab].set()
        assert worker.wait(5000)
        QTest.qWait(30)

    try:
        yield window, images, outputs, calls, start, finish
    finally:
        for e in release.values():
            e.set()
        for worker in workers:
            worker.request_stop()
            assert worker.wait(5000)
        app.processEvents()
        window.close()
        app.processEvents()


def test_a_drop_cannot_replace_an_active_batch(batch):
    window, images, outputs, calls, start, finish = batch
    worker = start("uc")
    assert not window.uc_drop_zone.acceptDrops()
    window.uc_drop_zone.files_dropped.emit([str(images[2])])
    assert window.uc_images == images[:2]
    assert window.uc_worker is worker
    assert not window.uc_btn_process.isEnabled()
    finish("uc", worker)
    assert window.uc_worker is None
    assert window.uc_drop_zone.acceptDrops() and window.uc_btn_process.isEnabled()
    assert calls["uc"] == images[:2]
    assert [file.read_bytes() for file in outputs["uc"].iterdir()] == [b"uc", b"uc"]


def test_closing_waits_for_each_active_tab_to_finish_its_current_save(batch):
    window, images, outputs, calls, start, finish = batch
    uncrop = start("uc")
    remove_bg = start("rb")
    assert window.close() is False
    assert window.isVisible()
    finish("uc", uncrop)
    assert window.isVisible()
    finish("rb", remove_bg)
    assert not window.isVisible()
    assert calls == {"uc": images[:1], "rb": images[:1]}
    assert [file.read_bytes() for file in outputs["uc"].iterdir()] == [b"uc"]
    assert [file.read_bytes() for file in outputs["rb"].iterdir()] == [b"rb"]
