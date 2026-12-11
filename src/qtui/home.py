# Copyright (C) 2022-2026 The MIO-KITCHEN-SOURCE Project
#
# Licensed under the GNU AFFERO GENERAL PUBLIC LICENSE, Version 3.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      https://www.gnu.org/licenses/agpl-3.0.en.html#license-text
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import datetime
import json
import logging
import os
import random
import shutil

from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import Theme, isDarkTheme

from src.core import utils
from src.core.utils import prog_path, tool_bin
from src.qtui.material_theme import material_palette
from src.qtui.settings_cfg import cfg
from src.qtui.widgets import ClickableLabel


class _SummaryWorker(QThread):
    completed = Signal(object)

    def __init__(self, project_name, project_path, working_folder):
        super().__init__()
        self.project_name = project_name
        self.project_path = project_path
        self.working_folder = working_folder
        self.include_heavy = True

    def run(self):
        result = {
            "project_name": self.project_name,
            "working_folder": self.working_folder,
            "project_size": None,
            "item_count": 0,
            "created_time": None,
            "free_space": None,
            "project_count": 0,
            "partition_count": 0,
            "partition_names": [],
            "android_info": {},
            "details_scanned": self.include_heavy,
        }
        try:
            if os.path.isdir(self.working_folder):
                result["project_count"] = sum(
                    1 for entry in os.scandir(self.working_folder)
                    if entry.is_dir(follow_symlinks=False)
                    and not entry.name.startswith(".")
                    and entry.name not in {"bin", "src", "readmes"}
                )
                result["free_space"] = shutil.disk_usage(self.working_folder).free
        except OSError:
            logging.exception("Unable to read the project workspace summary")

        try:
            if self.project_name and os.path.isdir(self.project_path):
                info = os.stat(self.project_path)
                result["created_time"] = getattr(info, "st_birthtime", info.st_ctime)
                parts_info_path = os.path.join(self.project_path, "config", "parts_info")
                if os.path.isfile(parts_info_path):
                    try:
                        with open(parts_info_path, encoding="utf-8") as parts_file:
                            parts_info = json.load(parts_file)
                        if isinstance(parts_info, dict):
                            result["partition_names"] = list(parts_info)
                            result["partition_count"] = len(parts_info)
                    except (OSError, ValueError):
                        logging.exception("Unable to read project partition summary: %s", parts_info_path)
                if self.include_heavy:
                    size = 0
                    item_count = 0
                    build_prop_paths = []
                    for root, directories, files in os.walk(self.project_path, onerror=self._log_walk_error):
                        if self.isInterruptionRequested():
                            return
                        directories[:] = [name for name in directories if not os.path.islink(os.path.join(root, name))]
                        if "build.prop" in files:
                            build_prop_paths.append(os.path.join(root, "build.prop"))
                        for filename in files:
                            file_path = os.path.join(root, filename)
                            try:
                                if not os.path.islink(file_path):
                                    size += os.path.getsize(file_path)
                                    item_count += 1
                            except OSError:
                                logging.exception("Unable to read project file metadata: %s", file_path)
                    result["project_size"] = size
                    result["item_count"] = item_count
                    if build_prop_paths:
                        build_prop_paths.sort(key=lambda path: self._build_prop_priority(path))
                        result["android_info"] = self._read_android_info(build_prop_paths[0])
        except OSError:
            logging.exception("Unable to read the current project summary: %s", self.project_path)

        if not self.isInterruptionRequested():
            self.completed.emit(result)

    @staticmethod
    def _log_walk_error(error):
        logging.error("Unable to scan project directory: %s", error)

    @staticmethod
    def _build_prop_priority(path):
        path = path.replace("\\", "/").lower()
        priorities = (
            "/system/system/build.prop",
            "/system/build.prop",
            "/vendor/build.prop",
            "/product/build.prop",
            "/system/vendor/build.prop",
            "/build.prop",
        )
        for index, suffix in enumerate(priorities):
            if path.endswith(suffix):
                return index
        return len(priorities)

    @staticmethod
    def _read_android_info(path):
        properties = {}
        try:
            with open(path, encoding="utf-8", errors="replace") as build_prop:
                for line in build_prop:
                    line = line.strip()
                    if not line or line.startswith(("#", ";")):
                        continue
                    key, separator, value = line.partition("=")
                    if separator:
                        properties[key.strip()] = value.strip()
        except OSError:
            logging.exception("Unable to read Android build properties: %s", path)
            return {}

        def first_value(*keys):
            return next((properties[key] for key in keys if properties.get(key)), "—")

        return {
            "model": first_value("ro.product.model", "ro.product.system.model", "ro.product.vendor.model"),
            "manufacturer": first_value(
                "ro.product.manufacturer", "ro.product.system.manufacturer", "ro.product.vendor.manufacturer"
            ),
            "codename": first_value("ro.product.device", "ro.product.system.device", "ro.product.vendor.device"),
            "board": first_value(
                "ro.soc.model", "ro.board.platform", "ro.product.board", "ro.hardware"
            ),
            "android": first_value("ro.build.version.release", "ro.system.build.version.release"),
            "api": first_value("ro.build.version.sdk", "ro.system.build.version.sdk"),
            "security_patch": first_value(
                "ro.build.version.security_patch", "ro.system.build.version.security_patch"
            ),
            "build": first_value(
                "ro.build.display.id", "ro.build.id", "ro.build.version.incremental"
            ),
        }


class _ClickableCard(QFrame):
    """Card that behaves like a button (whole surface clickable)."""

    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def enterEvent(self, event):
        # Material 3 state layer: subtle tonal highlight on hover.
        try:
            palette = material_palette()
            self.setStyleSheet(
                f"background-color: {palette.surface_container_high};")
        except Exception:
            pass
        super().enterEvent(event)

    def leaveEvent(self, event):
        try:
            palette = material_palette()
            self.setStyleSheet(
                f"background-color: {palette.surface_container_low};")
        except Exception:
            pass
        super().leaveEvent(event)


class HomePage(QWidget):
    """ROM workspace dashboard (tech edition layout)."""

    openTool = Signal(str)
    romDropped = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("HomePage")
        self.setAcceptDrops(True)
        self._summary_threads = set()
        self._theme_styled_widgets = []
        self._telemetry_bars = {}
        self._drop_zone_active = False
        self._init_ui()
        cfg.themeChanged.connect(self._apply_theme)
        self._apply_theme()
        cfg.currentProjectName.valueChanged.connect(self._on_project_changed)
        cfg.workingFolder.valueChanged.connect(self._on_project_changed)
        self._on_project_changed()

    # ------------------------------------------------------------------ UI
    def _init_ui(self):
        light = material_palette(Theme.LIGHT)
        dark = material_palette(Theme.DARK)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        container = QWidget()
        root = QVBoxLayout(container)
        # Compact dashboard density (the controls remain large enough for
        # touch/mouse use, but the workspace shows more information at once).
        root.setContentsMargins(12, 10, 12, 8)
        root.setSpacing(8)
        scroll.setWidget(container)
        outer.addWidget(scroll)

        # Header -------------------------------------------------------
        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel(self.tr("ROM WORKSPACE"))
        self._set_theme_style(
            title, f"color: {dark.on_surface};", f"color: {light.on_surface};",
            "font-size: 19px; font-weight: 800; letter-spacing: 0.5px;")
        subtitle = QLabel(self.tr("Build, inspect and patch your Android images."))
        self._set_theme_style(
            subtitle, f"color: {dark.on_surface_variant};",
            f"color: {light.on_surface_variant};", "font-size: 12px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch(1)

        self.device_chip = QFrame()
        self.device_chip.setObjectName("DeviceChip")
        chip_layout = QVBoxLayout(self.device_chip)
        chip_layout.setContentsMargins(10, 5, 10, 5)
        chip_layout.setSpacing(0)
        chip_caption = QLabel(self.tr("DEVICE PROFILE"))
        self._set_theme_style(
            chip_caption, f"color: {dark.primary};", f"color: {light.primary};",
            "font-size: 10px; font-weight: 700; letter-spacing: 2px;")
        self.device_chip_value = QLabel(self.tr("No device • Android ?"))
        self._set_theme_style(
            self.device_chip_value, f"color: {dark.on_surface};",
            f"color: {light.on_surface};", "font-size: 12px; font-weight: 600;")
        chip_layout.addWidget(chip_caption)
        chip_layout.addWidget(self.device_chip_value)
        header.addWidget(self.device_chip)
        root.addLayout(header)

        # Hero ---------------------------------------------------------
        hero = QFrame()
        hero.setObjectName("HeroCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(12, 10, 12, 10)
        hero_layout.setSpacing(12)

        self.drop_zone = QFrame(hero)
        self.drop_zone.setObjectName("DropZone")
        self.drop_zone.setMinimumWidth(220)
        drop_layout = QVBoxLayout(self.drop_zone)
        drop_layout.setContentsMargins(12, 10, 12, 10)
        drop_layout.setSpacing(6)
        drop_title = QLabel(self.tr("DROP A ROM IMAGE"))
        self._set_theme_style(
            drop_title, f"color: {dark.on_surface};", f"color: {light.on_surface};",
            "font-size: 15px; font-weight: 800; letter-spacing: 1px;")
        drop_desc = QLabel(
            self.tr("Drag boot.img, super.img or payload.bin here to begin."))
        drop_desc.setWordWrap(True)
        self._set_theme_style(
            drop_desc, f"color: {dark.on_surface_variant};",
            f"color: {light.on_surface_variant};", "font-size: 12px;")
        choose_btn = QPushButton(self.tr("CHOOSE FILE"), self.drop_zone)
        choose_btn.setObjectName("PrimaryAction")
        choose_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        choose_btn.clicked.connect(self.choose_file)
        drop_layout.addWidget(drop_title)
        drop_layout.addWidget(drop_desc)
        drop_layout.addStretch(1)
        drop_layout.addWidget(choose_btn, 0, Qt.AlignmentFlag.AlignLeft)
        hero_layout.addWidget(self.drop_zone, 4)

        pipeline = QVBoxLayout()
        pipeline.setSpacing(4)
        pipeline_caption = QLabel(self.tr("ACTIVE PIPELINE"))
        self._set_theme_style(
            pipeline_caption, f"color: {dark.primary};", f"color: {light.primary};",
            "font-size: 10px; font-weight: 700; letter-spacing: 2px;")
        pipeline_title = QLabel(self.tr("Ready for your next build"))
        self._set_theme_style(
            pipeline_title, f"color: {dark.on_surface};", f"color: {light.on_surface};",
            "font-size: 14px; font-weight: 700;")
        pipeline_desc = QLabel(self.tr("Automatic context + fs_config patching enabled"))
        self._set_theme_style(
            pipeline_desc, f"color: {dark.on_surface_variant};",
            f"color: {light.on_surface_variant};", "font-size: 11px;")
        pipeline.addWidget(pipeline_caption)
        pipeline.addWidget(pipeline_title)
        pipeline.addWidget(pipeline_desc)
        pipeline.addSpacing(8)

        steps = QHBoxLayout()
        steps.setSpacing(10)
        for number, name, desc in (
            (1, self.tr("IMPORT"), self.tr("select image")),
            (2, self.tr("INSPECT"), self.tr("analyze partitions")),
            (3, self.tr("EXPORT"), self.tr("build output")),
        ):
            step = QHBoxLayout()
            step.setSpacing(8)
            badge = QLabel(str(number))
            badge.setFixedSize(20, 20)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._set_theme_style(
                badge, f"color: {dark.on_primary}; background-color: {dark.primary};",
                f"color: {light.on_primary}; background-color: {light.primary};",
                "border-radius: 10px; font-size: 10px; font-weight: 700;")
            texts = QVBoxLayout()
            texts.setSpacing(0)
            name_label = QLabel(name)
            self._set_theme_style(
                name_label, f"color: {dark.on_surface};", f"color: {light.on_surface};",
                "font-size: 11px; font-weight: 700;")
            desc_label = QLabel(desc)
            self._set_theme_style(
                desc_label, f"color: {dark.on_surface_variant};",
                f"color: {light.on_surface_variant};", "font-size: 10px;")
            texts.addWidget(name_label)
            texts.addWidget(desc_label)
            step.addWidget(badge)
            step.addLayout(texts)
            steps.addLayout(step)
        steps.addStretch(1)
        pipeline.addLayout(steps)
        pipeline.addStretch(1)
        hero_layout.addLayout(pipeline, 6)
        root.addWidget(hero)

        # Quick actions ------------------------------------------------
        section = QLabel(self.tr("QUICK ACTIONS"))
        self._set_theme_style(
            section, f"color: {dark.on_surface};", f"color: {light.on_surface};",
            "font-size: 13px; font-weight: 800; letter-spacing: 1px;")
        root.addWidget(section)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        for key, name, desc, glyph, accent in (
            ("unpack", self.tr("UNPACK"), self.tr("Extract Android images"), "⤓", dark.secondary),
            ("repack", self.tr("REPACK"), self.tr("Create production image"), "⤒", dark.primary),
            ("patch", self.tr("PATCH"), self.tr("Apply safe modifications"), "✦", dark.tertiary),
        ):
            actions.addWidget(self._action_card(key, name, desc, glyph, accent), 1)
        root.addLayout(actions)

        # Bottom: recent workspaces + telemetry -------------------------
        bottom = QHBoxLayout()
        bottom.setSpacing(8)

        recent_card = QFrame()
        recent_card.setObjectName("RecentCard")
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(12, 10, 12, 8)
        recent_layout.setSpacing(6)
        recent_header = QHBoxLayout()
        recent_title = QLabel(self.tr("RECENT WORKSPACES"))
        self._set_theme_style(
            recent_title, f"color: {dark.on_surface};", f"color: {light.on_surface};",
            "font-size: 13px; font-weight: 800; letter-spacing: 1px;")
        recent_header.addWidget(recent_title)
        recent_header.addStretch(1)
        disk_caption = QLabel(self.tr("Free disk:"))
        self._set_theme_style(
            disk_caption, f"color: {dark.on_surface_variant};",
            f"color: {light.on_surface_variant};", "font-size: 11px;")
        recent_header.addWidget(disk_caption)
        self.summary_values = {}
        self.summary_values["free_space"] = QLabel("—")
        self.summary_values["project_count"] = QLabel("0")
        self.summary_values["project_size"] = QLabel("—")
        self._set_theme_style(
            self.summary_values["free_space"], f"color: {dark.secondary};",
            f"color: {light.secondary};",
            "font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace;"
            " font-size: 12px; font-weight: 600;")
        recent_header.addWidget(self.summary_values["free_space"])
        recent_layout.addLayout(recent_header)

        self.recent_layout = QVBoxLayout()
        self.recent_layout.setSpacing(0)
        recent_layout.addLayout(self.recent_layout)
        recent_layout.addStretch(1)
        bottom.addWidget(recent_card, 3)

        telemetry_card = QFrame()
        telemetry_card.setObjectName("TelemetryCard")
        telemetry_layout = QVBoxLayout(telemetry_card)
        telemetry_layout.setContentsMargins(12, 10, 12, 8)
        telemetry_layout.setSpacing(8)
        telemetry_title = QLabel(self.tr("SYSTEM TELEMETRY"))
        self._set_theme_style(
            telemetry_title, f"color: {dark.on_surface};", f"color: {light.on_surface};",
            "font-size: 13px; font-weight: 800; letter-spacing: 1px;")
        telemetry_layout.addWidget(telemetry_title)

        self.cpu_value = self._telemetry_row(telemetry_layout, self.tr("CPU"))
        self.mem_value = self._telemetry_row(telemetry_layout, self.tr("MEMORY"))
        self.tools_value = self._telemetry_row(telemetry_layout, self.tr("TOOLS"))
        telemetry_layout.addStretch(1)

        self.lbl_msg = QLabel(self.tr("Hi! What can I do for you? ✨"))
        self.lbl_msg.setWordWrap(True)
        self.lbl_msg.setObjectName("CompanionMessage")
        self._set_theme_style(
            self.lbl_msg, f"color: {dark.on_surface_variant};",
            f"color: {light.on_surface_variant};", "font-size: 11px;")
        telemetry_layout.addWidget(self.lbl_msg)
        bottom.addWidget(telemetry_card, 2)
        root.addLayout(bottom, 1)

        footer = QLabel(self.tr("MIO-KITCHEN  •  ALWAYS FREE, USERS FIRST"))
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._set_theme_style(
            footer, f"color: {dark.on_surface_variant};",
            f"color: {light.on_surface_variant};",
            "font-size: 10px; letter-spacing: 3px;")
        root.addWidget(footer)

    def _action_card(self, key, title, desc, glyph, accent):
        light = material_palette(Theme.LIGHT)
        dark = material_palette(Theme.DARK)
        card = _ClickableCard()
        card.setObjectName("ActionCard")
        card.clicked.connect(lambda k=key: self.openTool.emit(k))
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 10, 12, 8)
        layout.setSpacing(4)
        badge = QLabel(glyph)
        badge.setFixedSize(32, 32)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._set_theme_style(
            badge, f"color: #0B0716; background-color: {accent};",
            f"color: #FFFFFF; background-color: {accent};",
            "border-radius: 16px; font-size: 17px; font-weight: 700;")
        title_label = QLabel(title)
        self._set_theme_style(
            title_label, f"color: {dark.on_surface};", f"color: {light.on_surface};",
            "font-size: 13px; font-weight: 800; letter-spacing: 1px;")
        desc_label = QLabel(desc)
        self._set_theme_style(
            desc_label, f"color: {dark.on_surface_variant};",
            f"color: {light.on_surface_variant};", "font-size: 11px;")
        open_label = ClickableLabel(self.tr("OPEN TOOL  →"))
        self._set_theme_style(
            open_label, f"color: {accent};", f"color: {accent};",
            "font-size: 11px; font-weight: 700;")
        open_label.clicked.connect(lambda k=key: self.openTool.emit(k))
        layout.addWidget(badge)
        layout.addWidget(title_label)
        layout.addWidget(desc_label)
        layout.addStretch(1)
        layout.addWidget(open_label)
        return card

    def _telemetry_row(self, layout, name):
        light = material_palette(Theme.LIGHT)
        dark = material_palette(Theme.DARK)
        row = QVBoxLayout()
        row.setSpacing(4)
        head = QHBoxLayout()
        label = QLabel(name)
        self._set_theme_style(
            label, f"color: {dark.on_surface_variant};",
            f"color: {light.on_surface_variant};",
            "font-size: 11px; font-weight: 600; letter-spacing: 1px;")
        value = QLabel("0%")
        self._set_theme_style(
            value, f"color: {dark.on_surface};", f"color: {light.on_surface};",
            "font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace;"
            " font-size: 13px; font-weight: 600;")
        head.addWidget(label)
        head.addStretch(1)
        head.addWidget(value)
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(0)
        bar.setTextVisible(False)
        bar.setFixedHeight(8)
        self._telemetry_bars[name] = bar
        row.addLayout(head)
        row.addWidget(bar)
        layout.addLayout(row)
        return value

    # --------------------------------------------------------------- theme
    def _set_theme_style(self, widget, dark_colors, light_colors, common=""):
        self._theme_styled_widgets.append((widget, dark_colors, light_colors, common))
        widget.setStyleSheet(f"{dark_colors} {common}")

    def _apply_theme(self, *_args):
        dark_mode = isDarkTheme()
        palette = material_palette()
        self.setStyleSheet(f"""
            #HomePage {{
                background-color: {palette.surface};
                color: {palette.on_surface};
                font-family: 'Inter', 'Google Sans', 'Roboto', 'Noto Sans', 'Segoe UI', sans-serif;
            }}
            #HomePage QLabel {{
                border: none;
                background: transparent;
            }}
            #HomePage QFrame#HeroCard, #HomePage QFrame#RecentCard,
            #HomePage QFrame#TelemetryCard, #HomePage QFrame#ActionCard,
            #HomePage QFrame#DeviceChip {{
                background-color: {palette.surface_container_low};
                border: 1px solid {palette.outline_variant};
                border-radius: 10px;
            }}
            #HomePage QFrame#ActionCard:hover {{
                background-color: {palette.surface_container_high};
            }}
            #HomePage QFrame#DropZone {{
                background-color: {palette.surface_container};
                border: 1px dashed {palette.outline};
                border-radius: 9px;
            }}
        """)
        valid_styles = []
        for widget, dark_colors, light_colors, common in self._theme_styled_widgets:
            from shiboken6 import isValid
            if not isValid(widget):
                continue
            colors = dark_colors if dark_mode else light_colors
            widget.setStyleSheet(f"{colors} {common}")
            valid_styles.append((widget, dark_colors, light_colors, common))
        self._theme_styled_widgets = valid_styles

        if self._drop_zone_active:
            self.drop_zone.setStyleSheet(
                f"QFrame#DropZone {{ border: 2px solid {palette.primary};"
                f" background-color: {palette.primary_container}; border-radius: 14px; }}")

    # ---------------------------------------------------------- interactions
    def choose_file(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            self.tr("Select Android images"),
            cfg.workingFolder.value,
            self.tr("Android images (*.img *.bin *.zip *.tar.md5 *.kdz *.dz *.ofp *.pac *.ops *.ozip);;All files (*)"),
        )
        if paths:
            self.romDropped.emit(paths)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_drop_active(True)
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._set_drop_active(False)
        event.accept()

    def dropEvent(self, event):
        self._set_drop_active(False)
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            paths = [url.toLocalFile() for url in event.mimeData().urls() if url.toLocalFile()]
            if paths:
                self.romDropped.emit(paths)

    def _set_drop_active(self, active):
        if self._drop_zone_active == active:
            return
        self._drop_zone_active = active
        self._apply_theme()

    # --------------------------------------------------------------- data
    def _on_project_changed(self, *_args):
        for thread in tuple(self._summary_threads):
            if thread.isRunning():
                thread.requestInterruption()
        self.refresh_summary(include_heavy=False)

    def refresh_summary(self, include_heavy=True):
        project_name = cfg.currentProjectName.value
        working_folder = cfg.workingFolder.value
        project_path = os.path.join(working_folder, project_name) if project_name else ""

        self.summary_values["project_size"].setText(self.tr("Loading..."))
        self.summary_values["free_space"].setText(self.tr("Loading..."))
        self.summary_values["project_count"].setText("…")
        self.device_chip_value.setText(self.tr("Scanning..."))

        for thread in tuple(self._summary_threads):
            if thread.isRunning():
                thread.requestInterruption()

        worker = _SummaryWorker(project_name, project_path, working_folder)
        worker.setParent(self)
        self._summary_threads.add(worker)
        worker.completed.connect(self._apply_summary)
        worker.finished.connect(lambda thread=worker: self._discard_summary_thread(thread))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _discard_summary_thread(self, thread):
        self._summary_threads.discard(thread)

    def _apply_summary(self, result):
        if (
            result["project_name"] != cfg.currentProjectName.value
            or result["working_folder"] != cfg.workingFolder.value
        ):
            return

        self.summary_values["project_count"].setText(str(result["project_count"]))
        self.summary_values["project_size"].setText(
            utils.hum_convert(result["project_size"]) if result["project_size"] is not None
            else self.tr("Not scanned") if not result["details_scanned"]
            else self.tr("No project")
        )
        self.summary_values["free_space"].setText(
            utils.hum_convert(result["free_space"]) if result["free_space"] is not None
            else self.tr("Unavailable")
        )

        info = result["android_info"] or {}
        model = info.get("model") or ""
        manufacturer = info.get("manufacturer") or ""
        android = info.get("android") or "?"
        if model and model != "—":
            device = f"{manufacturer} {model}".strip()
        else:
            device = self.tr("No device")
        self.device_chip_value.setText(f"{device} • Android {android}")

        self._refresh_recent_workspaces(result)
        self._refresh_telemetry()

    def _refresh_recent_workspaces(self, result=None):
        light = material_palette(Theme.LIGHT)
        dark = material_palette(Theme.DARK)
        while self.recent_layout.count():
            item = self.recent_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        working_folder = cfg.workingFolder.value
        entries = []
        try:
            with os.scandir(working_folder) as scan:
                for entry in scan:
                    if (entry.is_dir(follow_symlinks=False)
                            and not entry.name.startswith(".")
                            and entry.name not in {"bin", "src", "readmes"}):
                        try:
                            entries.append((entry.stat().st_mtime, entry.name, entry.path))
                        except OSError:
                            continue
        except OSError:
            logging.exception("Unable to list workspaces: %s", working_folder)
        entries.sort(reverse=True)

        if not entries:
            empty = QLabel(self.tr("No workspaces yet. Drop a ROM image to start."))
            self._set_theme_style(
                empty, f"color: {dark.on_surface_variant};",
                f"color: {light.on_surface_variant};", "font-size: 12px; padding: 10px 2px;")
            self.recent_layout.addWidget(empty)
            return

        for mtime, name, path in entries[:4]:
            row = QFrame()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(2, 5, 2, 5)
            row_layout.setSpacing(8)
            name_label = QLabel(name)
            self._set_theme_style(
                name_label, f"color: {dark.on_surface};", f"color: {light.on_surface};",
                "font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace;"
                " font-size: 12px; font-weight: 600;")
            parts = self._project_part_count(path)
            info_label = QLabel(
                self.tr("{} partitions").format(parts) if parts else self.tr("workspace"))
            self._set_theme_style(
                info_label, f"color: {dark.on_surface_variant};",
                f"color: {light.on_surface_variant};", "font-size: 11px;")
            status_label = QLabel(self.tr("Ready"))
            self._set_theme_style(
                status_label, f"color: {dark.secondary};", f"color: {light.secondary};",
                "font-size: 11px; font-weight: 600;")
            time_label = QLabel(self._relative_time(mtime))
            self._set_theme_style(
                time_label, f"color: {dark.on_surface_variant};",
                f"color: {light.on_surface_variant};", "font-size: 11px;")
            row_layout.addWidget(name_label, 1)
            row_layout.addWidget(info_label)
            row_layout.addWidget(status_label)
            row_layout.addWidget(time_label)
            self.recent_layout.addWidget(row)

    @staticmethod
    def _project_part_count(path):
        parts_path = os.path.join(path, "config", "parts_info")
        if not os.path.isfile(parts_path):
            return 0
        try:
            with open(parts_path, encoding="utf-8") as parts_file:
                data = json.load(parts_file)
            return len(data) if isinstance(data, dict) else 0
        except (OSError, ValueError):
            return 0

    def _relative_time(self, timestamp):
        delta = datetime.datetime.now().timestamp() - timestamp
        if delta < 90:
            return self.tr("just now")
        if delta < 3600:
            return self.tr("{} min ago").format(int(delta // 60))
        if delta < 86400:
            return self.tr("{} h ago").format(int(delta // 3600))
        if delta < 2 * 86400:
            return self.tr("yesterday")
        return datetime.datetime.fromtimestamp(timestamp).strftime("%b %d")

    def _refresh_telemetry(self):
        cpu = 0
        try:
            load = os.getloadavg()[0]
            cpu = max(0, min(100, int(load / (os.cpu_count() or 1) * 100)))
        except (OSError, AttributeError):
            pass
        self.cpu_value.setText(f"{cpu}%")
        if "CPU" in self._telemetry_bars:
            self._telemetry_bars["CPU"].setValue(cpu)

        used = total = 0
        try:
            meminfo = {}
            with open("/proc/meminfo", encoding="utf-8") as mem:
                for line in mem:
                    key, _, rest = line.partition(":")
                    meminfo[key] = int(rest.strip().split()[0]) * 1024
            total = meminfo.get("MemTotal", 0)
            available = meminfo.get("MemAvailable", meminfo.get("MemFree", 0))
            used = total - available
        except (OSError, ValueError):
            pass
        if total:
            self.mem_value.setText(f"{used / 1024**3:.1f} / {total / 1024**3:.1f} GB")
            if "MEMORY" in self._telemetry_bars:
                self._telemetry_bars["MEMORY"].setValue(int(used / total * 100))
        else:
            self.mem_value.setText(self.tr("Unavailable"))

        tools = 0
        try:
            tools = sum(1 for entry in os.scandir(tool_bin) if entry.is_file())
        except OSError:
            pass
        self.tools_value.setText(self.tr("{} ready").format(tools))
        if "TOOLS" in self._telemetry_bars:
            self._telemetry_bars["TOOLS"].setValue(100 if tools else 0)

    # ------------------------------------------------------------ mascot
    def react(self):
        current_time = datetime.datetime.now()
        last_click = getattr(self, "_last_react_time", None)

        if last_click and (current_time - last_click).total_seconds() < 0.6:
            return
        self._last_react_time = current_time
        self.react_click_count = getattr(self, "react_click_count", 0) + 1

        hour = current_time.hour
        time_greeting = (
            self.tr("Good morning! ~_~") if 5 <= hour < 12
            else self.tr("Good afternoon! O^O") if 12 <= hour < 18
            else self.tr("Good evening! Zzz~~")
        )

        greetings = [
            self.tr("{} Need me to unpack some partitions? :>").format(time_greeting),
            self.tr("Master, let's patch some fresh fs_config mappings! w^w"),
            self.tr("MIO-KITCHEN is active! Let's build something awesome today! Pin~"),
            self.tr("Your ROM kitchen helper KeMiaoJiang is ready for commands! OwO"),
            self.tr("What can i do for ya~ :)"),
            self.tr("QwQ, I don't recognise this format!"),
            self.tr("Unpacking roms..."),
            self.tr("My binaries are the latest (￣▽￣)~* ")
        ]

        if self.react_click_count >= 15:
            self.lbl_msg.setText(self.tr("System Overload! Going to sleep... 💤"))
            self.react_click_count = 0
        elif self.react_click_count >= 7:
            self.lbl_msg.setText(
                self.tr("Wahh! Poke limit exceeded! Stop it, it tickles too much~! ヽ(≧Д≦)ノ"))
        else:
            self.lbl_msg.setText(random.choice(greetings))
