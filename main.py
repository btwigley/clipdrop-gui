# -*- coding: utf-8 -*-
"""
Clipdrop Tools — Uncrop Wallpaper & Remove Background
using the Clipdrop (Jasper) API.

Dependencies: PySide6, requests, Pillow, python-dotenv
    pip install PySide6 requests Pillow python-dotenv
"""

import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv
from PIL import Image
from PySide6.QtCore import Qt, Signal, QThread, QSize
from PySide6.QtGui import QCloseEvent, QPixmap, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

# ── Constants ────────────────────────────────────────────────────────────────

API_URL_UNCROP = "https://clipdrop-api.co/uncrop/v1"
API_URL_REMOVE_BG = "https://clipdrop-api.co/remove-background/v1"

MAX_EXTEND_PX = 2000
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

PRESET_RESOLUTIONS = {
    "1920 x 1080  (Full HD)": (1920, 1080),
    "2048 x 1152": (2048, 1152),
    "2560 x 1440  (QHD)": (2560, 1440),
    "3440 x 1440  (Ultrawide)": (3440, 1440),
    "3840 x 2160  (4K UHD)": (3840, 2160),
    "Custom": None,
}

TRANSPARENCY_HANDLING = {
    "Return input if non-opaque (default)": "return_input_if_non_opaque",
    "Discard alpha layer": "discard_alpha_layer",
}

OUTPUT_FORMATS = {
    "PNG  (transparent)": ("png", "image/png"),
    "WebP": ("webp", "image/webp"),
    "JPEG  (no transparency)": ("jpg", "image/jpeg"),
}

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #1a1a2e;
    color: #e0e0e0;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QGroupBox {
    border: 1px solid #30305a;
    border-radius: 8px;
    margin-top: 14px;
    padding: 16px 12px 12px 12px;
    font-weight: 600;
    font-size: 13px;
    color: #b0b0d0;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
}
QLineEdit, QSpinBox {
    background-color: #16213e;
    border: 1px solid #30305a;
    border-radius: 6px;
    padding: 6px 10px;
    color: #e0e0e0;
    selection-background-color: #4a6fa5;
}
QLineEdit:focus, QSpinBox:focus {
    border: 1px solid #4a6fa5;
}
QComboBox {
    background-color: #16213e;
    border: 1px solid #30305a;
    border-radius: 6px;
    padding: 6px 10px;
    color: #e0e0e0;
    min-width: 120px;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #16213e;
    border: 1px solid #30305a;
    color: #e0e0e0;
    selection-background-color: #4a6fa5;
}
QPushButton {
    background-color: #4a6fa5;
    border: none;
    border-radius: 6px;
    padding: 8px 18px;
    color: #ffffff;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #5a82b8;
}
QPushButton:pressed {
    background-color: #3a5a8a;
}
QPushButton:disabled {
    background-color: #2a2a4a;
    color: #606080;
}
QPushButton#btnProcess {
    background-color: #2ecc71;
    font-size: 14px;
    padding: 10px 28px;
}
QPushButton#btnProcess:hover {
    background-color: #3ddb80;
}
QPushButton#btnProcess:pressed {
    background-color: #27ae60;
}
QPushButton#btnProcess:disabled {
    background-color: #2a2a4a;
    color: #606080;
}
QPushButton#btnStop {
    background-color: #e74c3c;
}
QPushButton#btnStop:hover {
    background-color: #f05a4a;
}
QProgressBar {
    background-color: #16213e;
    border: 1px solid #30305a;
    border-radius: 6px;
    text-align: center;
    color: #e0e0e0;
    height: 22px;
}
QProgressBar::chunk {
    background-color: #4a6fa5;
    border-radius: 5px;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QStatusBar {
    background-color: #0f0f23;
    color: #808098;
    font-size: 12px;
}
QLabel#dropZone {
    background-color: #16213e;
    border: 2px dashed #30305a;
    border-radius: 10px;
    color: #606080;
    font-size: 14px;
}
QLabel#dropZone[dragOver="true"] {
    border-color: #4a6fa5;
    background-color: #1a2540;
    color: #8090b0;
}
QLabel#creditBadge {
    background-color: #16213e;
    border: 1px solid #30305a;
    border-radius: 12px;
    padding: 4px 12px;
    font-size: 12px;
    color: #a0a0c0;
}
QTabWidget::pane {
    border: 1px solid #30305a;
    border-radius: 0 0 8px 8px;
    background-color: #1a1a2e;
    top: -1px;
}
QTabBar::tab {
    background-color: #16213e;
    border: 1px solid #30305a;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 10px 24px;
    margin-right: 2px;
    color: #808098;
    font-weight: 600;
    font-size: 13px;
}
QTabBar::tab:selected {
    background-color: #1a1a2e;
    color: #e0e0f0;
    border-bottom: 2px solid #4a6fa5;
}
QTabBar::tab:hover:!selected {
    background-color: #1e1e3a;
    color: #b0b0d0;
}
"""

# ── API / Logic (no GUI dependencies) ────────────────────────────────────────


def compute_extensions(
    src_w: int, src_h: int, target_w: int, target_h: int
) -> Dict[str, int]:
    dw = target_w - src_w
    dh = target_h - src_h
    extend_left = dw // 2
    extend_right = dw - extend_left
    extend_up = dh // 2
    extend_down = dh - extend_up
    return {
        "extend_left": extend_left,
        "extend_right": extend_right,
        "extend_up": extend_up,
        "extend_down": extend_down,
    }


def validate_extensions(ext: Dict[str, int]) -> List[str]:
    warnings = []
    for key in ("extend_left", "extend_right", "extend_up", "extend_down"):
        if ext[key] > MAX_EXTEND_PX:
            warnings.append(f"{key}={ext[key]} exceeds API max of {MAX_EXTEND_PX}px")
    return warnings


def _mime_type(path: Path) -> str:
    return {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(path.suffix.lower(), "application/octet-stream")


def call_uncrop_api(
    image_path: Path,
    extensions: Dict[str, int],
    api_key: str,
    seed: Optional[int] = None,
) -> Tuple[Optional[bytes], dict]:
    info: dict = {}
    with open(image_path, "rb") as f:
        files = {"image_file": (image_path.name, f, _mime_type(image_path))}
        data = {k: str(v) for k, v in extensions.items()}
        if seed is not None:
            data["seed"] = str(seed)
        headers = {"x-api-key": api_key}
        resp = requests.post(
            API_URL_UNCROP, headers=headers, files=files, data=data, timeout=120
        )
    info["status_code"] = resp.status_code
    info["credits_remaining"] = resp.headers.get("x-remaining-credits")
    info["credits_consumed"] = resp.headers.get("x-credits-consumed")
    if resp.status_code == 200:
        return resp.content, info
    try:
        info["error"] = resp.json().get("error", resp.text)
    except Exception:
        info["error"] = resp.text
    return None, info


def call_remove_bg_api(
    image_path: Path,
    api_key: str,
    accept_mime: str = "image/png",
    transparency_handling: Optional[str] = None,
) -> Tuple[Optional[bytes], dict]:
    info: dict = {}
    with open(image_path, "rb") as f:
        files = {"image_file": (image_path.name, f, _mime_type(image_path))}
        data: dict = {}
        if transparency_handling:
            data["transparency_handling"] = transparency_handling
        headers = {"x-api-key": api_key, "accept": accept_mime}
        resp = requests.post(
            API_URL_REMOVE_BG, headers=headers, files=files, data=data, timeout=120
        )
    info["status_code"] = resp.status_code
    info["credits_remaining"] = resp.headers.get("x-remaining-credits")
    info["credits_consumed"] = resp.headers.get("x-credits-consumed")
    if resp.status_code == 200:
        return resp.content, info
    try:
        info["error"] = resp.json().get("error", resp.text)
    except Exception:
        info["error"] = resp.text
    return None, info


def collect_images(path: Path) -> List[Path]:
    if path.is_file():
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            return [path]
        return []
    if path.is_dir():
        return sorted(
            f
            for f in path.iterdir()
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
        )
    return []


def reserve_output_path(output_dir: Path, stem: str, suffix: str) -> Path:
    """Claim a file name nothing else holds, before any paid request is made.

    Tries "<stem><suffix>", then "<stem>-2<suffix>", "<stem>-3<suffix>", ...
    and creates the file empty so a later image in the same batch, an earlier
    run's output or another worker cannot take or overwrite it.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    n = 1
    while True:
        name = f"{stem}{suffix}" if n == 1 else f"{stem}-{n}{suffix}"
        path = output_dir / name
        try:
            with open(path, "xb"):
                return path
        except FileExistsError:
            n += 1


def save_result(path: Path, image_bytes: bytes) -> None:
    """Publish a complete image beside the reserved name."""
    fd, name = tempfile.mkstemp(prefix=f".{path.name}-", suffix=".part", dir=path.parent)
    stage = Path(name)
    try:
        os.close(fd)
        if stage.write_bytes(image_bytes) != len(image_bytes):
            raise OSError("Could not write the complete image.")
        stage.replace(path)
    finally:
        stage.unlink(missing_ok=True)


def _release(path: Optional[Path]) -> None:
    """Remove a reserved file that never received an image."""
    if path is None:
        return
    try:
        if path.exists() and path.stat().st_size == 0:
            path.unlink()
    except OSError:
        pass


# ── Worker Threads ───────────────────────────────────────────────────────────


class UncropWorker(QThread):
    progress = Signal(int, int)
    image_done = Signal(int, bool, str)
    credits_update = Signal(str)
    finished_all = Signal(int, int)
    log = Signal(str)

    def __init__(
        self,
        images: List[Path],
        target_w: int,
        target_h: int,
        output_dir: Path,
        api_key: str,
        seed: Optional[int],
    ):
        super().__init__()
        self.images = images
        self.target_w = target_w
        self.target_h = target_h
        self.output_dir = output_dir
        self.api_key = api_key
        self.seed = seed
        self._stop_requested = False

    def request_stop(self):
        self._stop_requested = True

    def run(self):
        success = 0
        failed = 0
        total = len(self.images)

        try:
            for i, img_path in enumerate(self.images):
                if self._stop_requested:
                    self.log.emit("Stopped by user.")
                    break

                self.progress.emit(i, total)
                out_path = None
                called_api = False
                try:
                    with Image.open(img_path) as img:
                        src_w, src_h = img.size

                    ext = compute_extensions(src_w, src_h, self.target_w, self.target_h)
                    warnings = validate_extensions(ext)

                    desc = (
                        f"{src_w}x{src_h} -> {self.target_w}x{self.target_h}  |  "
                        f"L={ext['extend_left']} R={ext['extend_right']} "
                        f"U={ext['extend_up']} D={ext['extend_down']}"
                    )
                    self.log.emit(f"{img_path.name}: {desc}")
                    for w in warnings:
                        self.log.emit(f"  WARNING: {w}")

                    out_path = reserve_output_path(
                        self.output_dir, f"{img_path.stem}_wallpaper", ".jpg"
                    )
                    called_api = True
                    img_bytes, info = call_uncrop_api(
                        img_path, ext, self.api_key, self.seed
                    )

                    if info.get("credits_remaining") is not None:
                        self.credits_update.emit(info["credits_remaining"])

                    if img_bytes is None:
                        _release(out_path)
                        status = info.get("status_code", "?")
                        error = info.get("error", "Unknown error")
                        self.image_done.emit(
                            i, False, f"HTTP {status}: {error}"
                        )
                        failed += 1
                        if status == 402:
                            self.log.emit("Out of credits — stopping.")
                            break
                    else:
                        save_result(out_path, img_bytes)
                        self.image_done.emit(i, True, str(out_path))
                        success += 1
                except Exception as e:
                    _release(out_path)
                    self.image_done.emit(i, False, f"{type(e).__name__}: {e}")
                    failed += 1

                # Space every request out, failed or not (HTTP 429 included).
                if called_api and i < total - 1 and not self._stop_requested:
                    time.sleep(1.1)
        finally:
            self.progress.emit(total, total)
            self.finished_all.emit(success, failed)


class RemoveBgWorker(QThread):
    progress = Signal(int, int)
    image_done = Signal(int, bool, str)
    credits_update = Signal(str)
    finished_all = Signal(int, int)
    log = Signal(str)

    def __init__(
        self,
        images: List[Path],
        output_dir: Path,
        api_key: str,
        accept_mime: str,
        output_ext: str,
        transparency_handling: Optional[str],
    ):
        super().__init__()
        self.images = images
        self.output_dir = output_dir
        self.api_key = api_key
        self.accept_mime = accept_mime
        self.output_ext = output_ext
        self.transparency_handling = transparency_handling
        self._stop_requested = False

    def request_stop(self):
        self._stop_requested = True

    def run(self):
        success = 0
        failed = 0
        total = len(self.images)

        try:
            for i, img_path in enumerate(self.images):
                if self._stop_requested:
                    self.log.emit("Stopped by user.")
                    break

                self.progress.emit(i, total)
                self.log.emit(f"{img_path.name}: Removing background...")
                out_path = None
                try:
                    out_path = reserve_output_path(
                        self.output_dir, f"{img_path.stem}-transparent", f".{self.output_ext}"
                    )
                    img_bytes, info = call_remove_bg_api(
                        img_path, self.api_key, self.accept_mime, self.transparency_handling
                    )

                    if info.get("credits_remaining") is not None:
                        self.credits_update.emit(info["credits_remaining"])

                    if img_bytes is None:
                        _release(out_path)
                        status = info.get("status_code", "?")
                        error = info.get("error", "Unknown error")
                        self.image_done.emit(
                            i, False, f"HTTP {status}: {error}"
                        )
                        failed += 1
                        if status == 402:
                            self.log.emit("Out of credits — stopping.")
                            break
                    else:
                        save_result(out_path, img_bytes)
                        self.image_done.emit(i, True, str(out_path))
                        success += 1
                except Exception as e:
                    _release(out_path)
                    self.image_done.emit(i, False, f"{type(e).__name__}: {e}")
                    failed += 1

                # Space every request out, failed or not (HTTP 429 included).
                if i < total - 1 and not self._stop_requested:
                    time.sleep(1.1)
        finally:
            self.progress.emit(total, total)
            self.finished_all.emit(success, failed)


# ── Thumbnail Card ───────────────────────────────────────────────────────────


class ImageCard(QFrame):
    """Small card showing thumbnail + filename + status."""

    def __init__(self, image_path: Path, parent=None):
        super().__init__(parent)
        self.setFixedHeight(60)
        self.setStyleSheet(
            "QFrame { background: #16213e; border-radius: 6px; margin: 2px 0; }"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(10)

        thumb = QLabel()
        pix = QPixmap(str(image_path))
        if not pix.isNull():
            pix = pix.scaled(
                QSize(48, 48), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
        thumb.setPixmap(pix)
        thumb.setFixedSize(48, 48)
        thumb.setAlignment(Qt.AlignCenter)
        layout.addWidget(thumb)

        info_col = QVBoxLayout()
        info_col.setSpacing(2)
        name = QLabel(image_path.name)
        name.setToolTip(str(image_path.parent))
        name.setStyleSheet("font-weight: 600; font-size: 12px; color: #d0d0e8;")
        try:
            with Image.open(image_path) as im:
                w, h = im.size
            dims = QLabel(f"{w} x {h}")
        except Exception:
            dims = QLabel("?")
        dims.setStyleSheet("font-size: 11px; color: #707090;")
        info_col.addWidget(name)
        info_col.addWidget(dims)
        layout.addLayout(info_col, 1)

        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.status_label.setStyleSheet("font-size: 11px; min-width: 80px;")
        layout.addWidget(self.status_label)

    def set_status(self, success: bool, text: str):
        if success:
            self.status_label.setText("Done")
            self.status_label.setStyleSheet(
                "font-size: 11px; color: #2ecc71; font-weight: 600; min-width: 80px;"
            )
        else:
            self.status_label.setText("Failed")
            self.status_label.setStyleSheet(
                "font-size: 11px; color: #e74c3c; font-weight: 600; min-width: 80px;"
            )
            self.setToolTip(text)

    def set_processing(self):
        self.status_label.setText("Processing...")
        self.status_label.setStyleSheet(
            "font-size: 11px; color: #f39c12; font-weight: 600; min-width: 80px;"
        )


# ── Drop Zone Label ──────────────────────────────────────────────────────────


class DropZoneLabel(QLabel):
    files_dropped = Signal(list)

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setProperty("dragOver", True)
            self.style().unpolish(self)
            self.style().polish(self)

    def dragLeaveEvent(self, event):
        self.setProperty("dragOver", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event: QDropEvent):
        self.setProperty("dragOver", False)
        self.style().unpolish(self)
        self.style().polish(self)
        paths = [url.toLocalFile() for url in event.mimeData().urls()]
        if paths:
            self.files_dropped.emit(paths)


# ── Main Window ──────────────────────────────────────────────────────────────


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Clipdrop Tools")
        self.setMinimumSize(680, 760)
        self.resize(720, 860)

        self.uc_worker: Optional[UncropWorker] = None
        self.uc_image_cards: Dict[int, ImageCard] = {}
        self.uc_images: List[Path] = []

        self.rb_worker: Optional[RemoveBgWorker] = None
        self.rb_image_cards: Dict[int, ImageCard] = {}
        self.rb_images: List[Path] = []
        self._closing = False

        load_dotenv(Path(__file__).parent / ".env")
        self._api_key = os.getenv("CLIPDROP_API_KEY", "")

        self._build_ui()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.uc_worker is None and self.rb_worker is None:
            super().closeEvent(event)
            return

        event.ignore()
        if self._closing:
            return
        self._closing = True
        self._uc_stop_processing()
        self._rb_stop_processing()
        self.tabs.setEnabled(False)
        self.statusBar().showMessage("Finishing the current images before closing...")

    def _close_when_idle(self) -> None:
        if self._closing and self.uc_worker is None and self.rb_worker is None:
            self.close()

    # ── UI Construction ──────────────────────────────────────────────────

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(20, 16, 20, 12)
        root.setSpacing(12)

        # ── Title row ────────────────────────────────────────────────────

        title_row = QHBoxLayout()
        title = QLabel("Clipdrop Tools")
        title.setStyleSheet(
            "font-size: 20px; font-weight: 700; color: #e0e0f0;"
        )
        title_row.addWidget(title)
        title_row.addStretch()
        self.credit_badge = QLabel("Credits: --")
        self.credit_badge.setObjectName("creditBadge")
        title_row.addWidget(self.credit_badge)
        root.addLayout(title_row)

        # ── Tab Widget ───────────────────────────────────────────────────

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_uncrop_tab(), "Uncrop Wallpaper")
        self.tabs.addTab(self._build_remove_bg_tab(), "Remove Background")
        root.addWidget(self.tabs, 1)

        # ── Log area (shared) ────────────────────────────────────────────

        log_group = QGroupBox("Log")
        lg_layout = QVBoxLayout(log_group)
        self.log_scroll = QScrollArea()
        self.log_scroll.setWidgetResizable(True)
        self.log_scroll.setMinimumHeight(100)
        self.log_content = QWidget()
        self.log_layout = QVBoxLayout(self.log_content)
        self.log_layout.setContentsMargins(8, 4, 8, 4)
        self.log_layout.setSpacing(1)
        self.log_layout.addStretch()
        self.log_scroll.setWidget(self.log_content)
        lg_layout.addWidget(self.log_scroll)
        root.addWidget(log_group)

        # ── Status bar ───────────────────────────────────────────────────

        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Ready")

    # ── Uncrop Tab ───────────────────────────────────────────────────────

    def _build_uncrop_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 8)
        layout.setSpacing(10)

        # Input
        input_group = QGroupBox("Input")
        ig_layout = QVBoxLayout(input_group)

        self.uc_drop_zone = DropZoneLabel(
            "Drag & drop images or a folder here\nor click Browse"
        )
        self.uc_drop_zone.setObjectName("dropZone")
        self.uc_drop_zone.setAlignment(Qt.AlignCenter)
        self.uc_drop_zone.setMinimumHeight(72)
        self.uc_drop_zone.files_dropped.connect(self._uc_on_files_dropped)
        ig_layout.addWidget(self.uc_drop_zone)

        browse_row = QHBoxLayout()
        self.uc_btn_browse_files = QPushButton("Browse Files")
        self.uc_btn_browse_files.clicked.connect(self._uc_browse_files)
        self.uc_btn_browse_folder = QPushButton("Browse Folder")
        self.uc_btn_browse_folder.clicked.connect(self._uc_browse_folder)
        self.uc_btn_clear = QPushButton("Clear")
        self.uc_btn_clear.clicked.connect(self._uc_clear_images)
        self.uc_btn_clear.setStyleSheet(
            "QPushButton { background-color: #3a3a5a; }"
            "QPushButton:hover { background-color: #4a4a6a; }"
        )
        browse_row.addWidget(self.uc_btn_browse_files)
        browse_row.addWidget(self.uc_btn_browse_folder)
        browse_row.addStretch()
        browse_row.addWidget(self.uc_btn_clear)
        ig_layout.addLayout(browse_row)
        layout.addWidget(input_group)

        # Image list
        self.uc_scroll_area = QScrollArea()
        self.uc_scroll_area.setWidgetResizable(True)
        self.uc_scroll_area.setMaximumHeight(180)
        self.uc_scroll_content = QWidget()
        self.uc_scroll_layout = QVBoxLayout(self.uc_scroll_content)
        self.uc_scroll_layout.setContentsMargins(0, 0, 0, 0)
        self.uc_scroll_layout.setSpacing(2)
        self.uc_scroll_layout.addStretch()
        self.uc_scroll_area.setWidget(self.uc_scroll_content)
        self.uc_scroll_area.setVisible(False)
        layout.addWidget(self.uc_scroll_area)

        # Settings
        settings_group = QGroupBox("Settings")
        sg_layout = QVBoxLayout(settings_group)

        res_row = QHBoxLayout()
        res_row.addWidget(QLabel("Resolution:"))
        self.uc_combo_res = QComboBox()
        for label in PRESET_RESOLUTIONS:
            self.uc_combo_res.addItem(label)
        self.uc_combo_res.setCurrentIndex(0)
        self.uc_combo_res.currentTextChanged.connect(self._uc_on_resolution_changed)
        res_row.addWidget(self.uc_combo_res, 1)

        self.uc_input_w = QSpinBox()
        self.uc_input_w.setRange(100, 8000)
        self.uc_input_w.setValue(1920)
        self.uc_input_w.setSuffix(" px")
        self.uc_input_h = QSpinBox()
        self.uc_input_h.setRange(100, 8000)
        self.uc_input_h.setValue(1080)
        self.uc_input_h.setSuffix(" px")
        self.uc_lbl_x = QLabel("x")
        self.uc_lbl_x.setAlignment(Qt.AlignCenter)
        self.uc_lbl_x.setFixedWidth(14)
        self.uc_input_w.setVisible(False)
        self.uc_input_h.setVisible(False)
        self.uc_lbl_x.setVisible(False)
        res_row.addWidget(self.uc_input_w)
        res_row.addWidget(self.uc_lbl_x)
        res_row.addWidget(self.uc_input_h)
        sg_layout.addLayout(res_row)

        out_row = QHBoxLayout()
        out_row.addWidget(QLabel("Output:"))
        self.uc_input_output = QLineEdit(str(Path("./output").resolve()))
        out_row.addWidget(self.uc_input_output, 1)
        btn_out = QPushButton("...")
        btn_out.setFixedWidth(36)
        btn_out.clicked.connect(self._uc_browse_output)
        out_row.addWidget(btn_out)
        sg_layout.addLayout(out_row)

        seed_row = QHBoxLayout()
        seed_row.addWidget(QLabel("Seed:"))
        self.uc_input_seed = QSpinBox()
        self.uc_input_seed.setRange(-1, 100000)
        self.uc_input_seed.setValue(-1)
        self.uc_input_seed.setSpecialValueText("None (random)")
        seed_row.addWidget(self.uc_input_seed)
        seed_row.addStretch()
        sg_layout.addLayout(seed_row)
        layout.addWidget(settings_group)

        # Action row
        action_row = QHBoxLayout()
        action_row.addStretch()
        self.uc_btn_process = QPushButton("Process")
        self.uc_btn_process.setObjectName("btnProcess")
        self.uc_btn_process.setEnabled(False)
        self.uc_btn_process.clicked.connect(self._uc_start_processing)
        action_row.addWidget(self.uc_btn_process)
        self.uc_btn_stop = QPushButton("Stop")
        self.uc_btn_stop.setObjectName("btnStop")
        self.uc_btn_stop.setVisible(False)
        self.uc_btn_stop.clicked.connect(self._uc_stop_processing)
        action_row.addWidget(self.uc_btn_stop)
        action_row.addStretch()
        layout.addLayout(action_row)

        # Progress
        self.uc_progress_bar = QProgressBar()
        self.uc_progress_bar.setVisible(False)
        layout.addWidget(self.uc_progress_bar)

        layout.addStretch()
        return tab

    # ── Remove Background Tab ────────────────────────────────────────────

    def _build_remove_bg_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 12, 12, 8)
        layout.setSpacing(10)

        # Input
        input_group = QGroupBox("Input")
        ig_layout = QVBoxLayout(input_group)

        self.rb_drop_zone = DropZoneLabel(
            "Drag & drop images or a folder here\nor click Browse"
        )
        self.rb_drop_zone.setObjectName("dropZone")
        self.rb_drop_zone.setAlignment(Qt.AlignCenter)
        self.rb_drop_zone.setMinimumHeight(72)
        self.rb_drop_zone.files_dropped.connect(self._rb_on_files_dropped)
        ig_layout.addWidget(self.rb_drop_zone)

        browse_row = QHBoxLayout()
        self.rb_btn_browse_files = QPushButton("Browse Files")
        self.rb_btn_browse_files.clicked.connect(self._rb_browse_files)
        self.rb_btn_browse_folder = QPushButton("Browse Folder")
        self.rb_btn_browse_folder.clicked.connect(self._rb_browse_folder)
        self.rb_btn_clear = QPushButton("Clear")
        self.rb_btn_clear.clicked.connect(self._rb_clear_images)
        self.rb_btn_clear.setStyleSheet(
            "QPushButton { background-color: #3a3a5a; }"
            "QPushButton:hover { background-color: #4a4a6a; }"
        )
        browse_row.addWidget(self.rb_btn_browse_files)
        browse_row.addWidget(self.rb_btn_browse_folder)
        browse_row.addStretch()
        browse_row.addWidget(self.rb_btn_clear)
        ig_layout.addLayout(browse_row)
        layout.addWidget(input_group)

        # Image list
        self.rb_scroll_area = QScrollArea()
        self.rb_scroll_area.setWidgetResizable(True)
        self.rb_scroll_area.setMaximumHeight(180)
        self.rb_scroll_content = QWidget()
        self.rb_scroll_layout = QVBoxLayout(self.rb_scroll_content)
        self.rb_scroll_layout.setContentsMargins(0, 0, 0, 0)
        self.rb_scroll_layout.setSpacing(2)
        self.rb_scroll_layout.addStretch()
        self.rb_scroll_area.setWidget(self.rb_scroll_content)
        self.rb_scroll_area.setVisible(False)
        layout.addWidget(self.rb_scroll_area)

        # Settings
        settings_group = QGroupBox("Settings")
        sg_layout = QVBoxLayout(settings_group)

        trans_row = QHBoxLayout()
        trans_row.addWidget(QLabel("Transparency:"))
        self.rb_combo_transparency = QComboBox()
        for label in TRANSPARENCY_HANDLING:
            self.rb_combo_transparency.addItem(label)
        self.rb_combo_transparency.setCurrentIndex(0)
        trans_row.addWidget(self.rb_combo_transparency, 1)
        sg_layout.addLayout(trans_row)

        fmt_row = QHBoxLayout()
        fmt_row.addWidget(QLabel("Output format:"))
        self.rb_combo_format = QComboBox()
        for label in OUTPUT_FORMATS:
            self.rb_combo_format.addItem(label)
        self.rb_combo_format.setCurrentIndex(0)
        fmt_row.addWidget(self.rb_combo_format, 1)
        sg_layout.addLayout(fmt_row)

        out_row = QHBoxLayout()
        out_row.addWidget(QLabel("Output:"))
        self.rb_input_output = QLineEdit(str(Path("./output").resolve()))
        out_row.addWidget(self.rb_input_output, 1)
        btn_out = QPushButton("...")
        btn_out.setFixedWidth(36)
        btn_out.clicked.connect(self._rb_browse_output)
        out_row.addWidget(btn_out)
        sg_layout.addLayout(out_row)
        layout.addWidget(settings_group)

        # Action row
        action_row = QHBoxLayout()
        action_row.addStretch()
        self.rb_btn_process = QPushButton("Process")
        self.rb_btn_process.setObjectName("btnProcess")
        self.rb_btn_process.setEnabled(False)
        self.rb_btn_process.clicked.connect(self._rb_start_processing)
        action_row.addWidget(self.rb_btn_process)
        self.rb_btn_stop = QPushButton("Stop")
        self.rb_btn_stop.setObjectName("btnStop")
        self.rb_btn_stop.setVisible(False)
        self.rb_btn_stop.clicked.connect(self._rb_stop_processing)
        action_row.addWidget(self.rb_btn_stop)
        action_row.addStretch()
        layout.addLayout(action_row)

        # Progress
        self.rb_progress_bar = QProgressBar()
        self.rb_progress_bar.setVisible(False)
        layout.addWidget(self.rb_progress_bar)

        layout.addStretch()
        return tab

    # ── Shared Helpers ───────────────────────────────────────────────────

    def _add_log(self, text: str):
        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("font-size: 11px; color: #a0a0c0; padding: 1px 0;")
        self.log_layout.takeAt(self.log_layout.count() - 1)
        self.log_layout.addWidget(lbl)
        self.log_layout.addStretch()
        self.log_scroll.verticalScrollBar().setValue(
            self.log_scroll.verticalScrollBar().maximum()
        )

    def _on_credits_update(self, remaining: str):
        self.credit_badge.setText(f"Credits: {remaining}")

    # ── Uncrop Tab — Slots ───────────────────────────────────────────────

    def _uc_on_resolution_changed(self, text: str):
        is_custom = text == "Custom"
        self.uc_input_w.setVisible(is_custom)
        self.uc_input_h.setVisible(is_custom)
        self.uc_lbl_x.setVisible(is_custom)

    def _uc_browse_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Images",
            "",
            "Images (*.jpg *.jpeg *.png *.webp);;All Files (*)",
        )
        if paths:
            self._uc_set_images([Path(p) for p in paths])

    def _uc_browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder:
            self._uc_set_images(collect_images(Path(folder)))

    def _uc_browse_output(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.uc_input_output.setText(folder)

    def _uc_on_files_dropped(self, paths: List[str]):
        if self._closing or self.uc_worker is not None:
            return
        all_images: list[Path] = []
        for p_str in paths:
            all_images.extend(collect_images(Path(p_str)))
        if all_images:
            self._uc_set_images(all_images)

    def _uc_set_images(self, paths: List[Path]):
        if self._closing or self.uc_worker is not None:
            return
        self._uc_clear_cards()
        self.uc_images = paths

        if not paths:
            self.uc_scroll_area.setVisible(False)
            self.uc_btn_process.setEnabled(False)
            self.uc_drop_zone.setText(
                "Drag & drop images or a folder here\nor click Browse"
            )
            self.statusBar().showMessage("Ready")
            return

        self.uc_scroll_area.setVisible(True)
        for index, p in enumerate(paths):
            card = ImageCard(p)
            self.uc_image_cards[index] = card
            self.uc_scroll_layout.insertWidget(
                self.uc_scroll_layout.count() - 1, card
            )

        self.uc_btn_process.setEnabled(True)
        count = len(paths)
        self.uc_drop_zone.setText(f"{count} image{'s' if count != 1 else ''} loaded")
        self.statusBar().showMessage(f"Uncrop: {count} image(s) ready")

    def _uc_clear_cards(self):
        for card in self.uc_image_cards.values():
            card.setParent(None)
            card.deleteLater()
        self.uc_image_cards.clear()

    def _uc_clear_images(self):
        self._uc_set_images([])

    def _uc_get_target_resolution(self) -> Tuple[int, int]:
        key = self.uc_combo_res.currentText()
        preset = PRESET_RESOLUTIONS.get(key)
        if preset is not None:
            return preset
        return self.uc_input_w.value(), self.uc_input_h.value()

    def _uc_start_processing(self):
        if self._closing or self.uc_worker is not None or not self.uc_images:
            return
        if not self._api_key:
            self._add_log("ERROR: No API key set in .env")
            self.statusBar().showMessage("Missing API key")
            return

        target_w, target_h = self._uc_get_target_resolution()
        output_dir = Path(self.uc_input_output.text())
        output_dir.mkdir(parents=True, exist_ok=True)
        seed = self.uc_input_seed.value() if self.uc_input_seed.value() >= 0 else None

        self.uc_btn_process.setEnabled(False)
        self.uc_btn_stop.setVisible(True)
        self.uc_btn_browse_files.setEnabled(False)
        self.uc_btn_browse_folder.setEnabled(False)
        self.uc_btn_clear.setEnabled(False)
        self.uc_drop_zone.setAcceptDrops(False)
        self.uc_progress_bar.setVisible(True)
        self.uc_progress_bar.setMaximum(len(self.uc_images))
        self.uc_progress_bar.setValue(0)

        for card in self.uc_image_cards.values():
            card.status_label.setText("")

        self._add_log(
            f"[Uncrop] Starting — {len(self.uc_images)} image(s), "
            f"target {target_w}x{target_h}, output: {output_dir}"
        )

        self.uc_worker = UncropWorker(
            self.uc_images, target_w, target_h, output_dir, self._api_key, seed
        )
        self.uc_worker.progress.connect(self._uc_on_progress)
        self.uc_worker.image_done.connect(self._uc_on_image_done)
        self.uc_worker.credits_update.connect(self._on_credits_update)
        self.uc_worker.finished_all.connect(self._uc_on_finished)
        self.uc_worker.finished.connect(self._uc_on_thread_finished)
        self.uc_worker.log.connect(self._add_log)
        self.uc_worker.start()

    def _uc_stop_processing(self):
        if self.uc_worker:
            self.uc_worker.request_stop()
            self.uc_btn_stop.setEnabled(False)
            self._add_log("[Uncrop] Stop requested — finishing current image...")

    def _uc_on_progress(self, current: int, total: int):
        self.uc_progress_bar.setValue(current)
        if current < total and current < len(self.uc_images):
            name = self.uc_images[current].name
            card = self.uc_image_cards.get(current)
            if card:
                card.set_processing()
            self.statusBar().showMessage(
                f"Uncrop {current + 1}/{total}: {name}"
            )

    def _uc_on_image_done(self, index: int, success: bool, message: str):
        card = self.uc_image_cards.get(index)
        filename = self.uc_images[index].name
        if card:
            card.set_status(success, message)
        status = "Done" if success else f"Failed: {message}"
        self._add_log(f"  {filename} — {status}")

    def _uc_on_finished(self, success: int, failed: int):
        self.uc_progress_bar.setValue(self.uc_progress_bar.maximum())
        summary = f"[Uncrop] Done — {success} succeeded, {failed} failed"
        self._add_log(summary)
        if not self._closing:
            self.statusBar().showMessage(summary)

    def _uc_on_thread_finished(self):
        self.uc_worker = None
        if self._closing:
            self._close_when_idle()
            return
        self.uc_drop_zone.setAcceptDrops(True)
        self.uc_btn_process.setEnabled(True)
        self.uc_btn_stop.setVisible(False)
        self.uc_btn_stop.setEnabled(True)
        self.uc_btn_browse_files.setEnabled(True)
        self.uc_btn_browse_folder.setEnabled(True)
        self.uc_btn_clear.setEnabled(True)

    # ── Remove BG Tab — Slots ────────────────────────────────────────────

    def _rb_browse_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Images",
            "",
            "Images (*.jpg *.jpeg *.png *.webp);;All Files (*)",
        )
        if paths:
            self._rb_set_images([Path(p) for p in paths])

    def _rb_browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder:
            self._rb_set_images(collect_images(Path(folder)))

    def _rb_browse_output(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.rb_input_output.setText(folder)

    def _rb_on_files_dropped(self, paths: List[str]):
        if self._closing or self.rb_worker is not None:
            return
        all_images: list[Path] = []
        for p_str in paths:
            all_images.extend(collect_images(Path(p_str)))
        if all_images:
            self._rb_set_images(all_images)

    def _rb_set_images(self, paths: List[Path]):
        if self._closing or self.rb_worker is not None:
            return
        self._rb_clear_cards()
        self.rb_images = paths

        if not paths:
            self.rb_scroll_area.setVisible(False)
            self.rb_btn_process.setEnabled(False)
            self.rb_drop_zone.setText(
                "Drag & drop images or a folder here\nor click Browse"
            )
            self.statusBar().showMessage("Ready")
            return

        self.rb_scroll_area.setVisible(True)
        for index, p in enumerate(paths):
            card = ImageCard(p)
            self.rb_image_cards[index] = card
            self.rb_scroll_layout.insertWidget(
                self.rb_scroll_layout.count() - 1, card
            )

        self.rb_btn_process.setEnabled(True)
        count = len(paths)
        self.rb_drop_zone.setText(f"{count} image{'s' if count != 1 else ''} loaded")
        self.statusBar().showMessage(f"Remove BG: {count} image(s) ready")

    def _rb_clear_cards(self):
        for card in self.rb_image_cards.values():
            card.setParent(None)
            card.deleteLater()
        self.rb_image_cards.clear()

    def _rb_clear_images(self):
        self._rb_set_images([])

    def _rb_start_processing(self):
        if self._closing or self.rb_worker is not None or not self.rb_images:
            return
        if not self._api_key:
            self._add_log("ERROR: No API key set in .env")
            self.statusBar().showMessage("Missing API key")
            return

        output_dir = Path(self.rb_input_output.text())
        output_dir.mkdir(parents=True, exist_ok=True)

        trans_key = self.rb_combo_transparency.currentText()
        transparency = TRANSPARENCY_HANDLING.get(trans_key)

        fmt_key = self.rb_combo_format.currentText()
        output_ext, accept_mime = OUTPUT_FORMATS[fmt_key]

        self.rb_btn_process.setEnabled(False)
        self.rb_btn_stop.setVisible(True)
        self.rb_btn_browse_files.setEnabled(False)
        self.rb_btn_browse_folder.setEnabled(False)
        self.rb_btn_clear.setEnabled(False)
        self.rb_drop_zone.setAcceptDrops(False)
        self.rb_progress_bar.setVisible(True)
        self.rb_progress_bar.setMaximum(len(self.rb_images))
        self.rb_progress_bar.setValue(0)

        for card in self.rb_image_cards.values():
            card.status_label.setText("")

        self._add_log(
            f"[Remove BG] Starting — {len(self.rb_images)} image(s), "
            f"format: {output_ext}, output: {output_dir}"
        )

        self.rb_worker = RemoveBgWorker(
            self.rb_images, output_dir, self._api_key,
            accept_mime, output_ext, transparency,
        )
        self.rb_worker.progress.connect(self._rb_on_progress)
        self.rb_worker.image_done.connect(self._rb_on_image_done)
        self.rb_worker.credits_update.connect(self._on_credits_update)
        self.rb_worker.finished_all.connect(self._rb_on_finished)
        self.rb_worker.finished.connect(self._rb_on_thread_finished)
        self.rb_worker.log.connect(self._add_log)
        self.rb_worker.start()

    def _rb_stop_processing(self):
        if self.rb_worker:
            self.rb_worker.request_stop()
            self.rb_btn_stop.setEnabled(False)
            self._add_log("[Remove BG] Stop requested — finishing current image...")

    def _rb_on_progress(self, current: int, total: int):
        self.rb_progress_bar.setValue(current)
        if current < total and current < len(self.rb_images):
            name = self.rb_images[current].name
            card = self.rb_image_cards.get(current)
            if card:
                card.set_processing()
            self.statusBar().showMessage(
                f"Remove BG {current + 1}/{total}: {name}"
            )

    def _rb_on_image_done(self, index: int, success: bool, message: str):
        card = self.rb_image_cards.get(index)
        filename = self.rb_images[index].name
        if card:
            card.set_status(success, message)
        status = "Done" if success else f"Failed: {message}"
        self._add_log(f"  {filename} — {status}")

    def _rb_on_finished(self, success: int, failed: int):
        self.rb_progress_bar.setValue(self.rb_progress_bar.maximum())
        summary = f"[Remove BG] Done — {success} succeeded, {failed} failed"
        self._add_log(summary)
        if not self._closing:
            self.statusBar().showMessage(summary)

    def _rb_on_thread_finished(self):
        self.rb_worker = None
        if self._closing:
            self._close_when_idle()
            return
        self.rb_drop_zone.setAcceptDrops(True)
        self.rb_btn_process.setEnabled(True)
        self.rb_btn_stop.setVisible(False)
        self.rb_btn_stop.setEnabled(True)
        self.rb_btn_browse_files.setEnabled(True)
        self.rb_btn_browse_folder.setEnabled(True)
        self.rb_btn_clear.setEnabled(True)


# ── Entry Point ──────────────────────────────────────────────────────────────


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_STYLESHEET)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
