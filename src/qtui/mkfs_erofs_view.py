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
"""Compact MKFS_EROFS workspace.

Builds Android compatible EROFS images from an extracted partition folder
using the same engine as the ROM workspace: ``fspatch`` + ``context_patch``
for the Android metadata, then the bundled ``mkfs.erofs`` binary.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import time
import uuid

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.core import contextpatch, fspatch
from src.core.erofs import (
    EROF_SLIDER_RANGES,
    build_mkfs_erofs_command,
    erofs_output_inside_source,
)
from src.core.posix import repair_erofs_symlinks
from src.core.utils import JsonEdit, tool_bin
from src.qtui.settings_cfg import cfg

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# The bundled binaries live in bin/<OS>/<arch>.  tool_bin resolves the right
# folder for the running platform (Linux x86_64, Linux loongarch64, Windows...).
MKFS_EROFS_BIN_DIR = tool_bin


def _clean_line(line: str) -> str:
    return _ANSI_RE.sub("", line).rstrip()


def _format_command(command: list[str]) -> str:
    if os.name == "nt":
        return subprocess.list2cmdline(command)
    return shlex.join(command)


class _SignalStream(io.TextIOBase):
    """File-like object that forwards the patch tools' prints as signals."""

    def __init__(self, emit):
        super().__init__()
        self._emit = emit
        self._buffer = ""

    def writable(self) -> bool:
        return True

    def write(self, text: str) -> int:
        self._buffer += text
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            if line.strip():
                self._emit(line)
        return len(text)

    def flush(self) -> None:
        if self._buffer.strip():
            self._emit(self._buffer.strip())
        self._buffer = ""


class _ErofsBuildWorker(QThread):
    """Runs fspatch/context_patcher and then mkfs.erofs off the UI thread."""

    log_line = Signal(str)
    build_finished = Signal(bool, str)

    def __init__(self, options: dict, parent=None):
        super().__init__(parent)
        self.options = options

    # ------------------------------------------------------------------ utils
    def _log(self, message: str) -> None:
        self.log_line.emit(message)

    def _run_patch(self, func, *args) -> None:
        stream = _SignalStream(self._log)
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            func(*args)
        stream.flush()

    # -------------------------------------------------------------------- run
    def run(self) -> None:
        try:
            ok, message = self._build()
        except Exception as error:  # noqa: BLE001 - reported in the console
            self._log(f"[ERRO] {error}")
            ok, message = False, str(error)
        self.build_finished.emit(ok, message)

    def _build(self) -> tuple[bool, str]:
        opts = self.options
        source = opts["source"]
        output = opts["output"]
        fs_config = opts.get("fs_config") or ""
        file_contexts = opts.get("file_contexts") or ""

        if not os.path.isdir(source):
            return False, f"Diretório de origem inválido: {source}"
        if not output:
            return False, "Arquivo de saída não informado."
        if erofs_output_inside_source(source, output):
            return False, "A imagem de saída não pode ficar dentro da pasta de origem."

        output_dir = os.path.dirname(os.path.abspath(output))
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        self._log("Inicializando MKFS_EROFS compiler...")
        self._log(f"Origem: {source}")

        if opts.get("fspatch"):
            if fs_config and os.path.isfile(fs_config):
                self._log(f"Executando fspatch: {fs_config}")
                self._run_patch(fspatch.main, source, fs_config)
            else:
                self._log("[AVISO] fspatch ativado, mas fs_config não foi encontrado. Ignorando.")

        if opts.get("contextpatch"):
            if file_contexts and os.path.isfile(file_contexts):
                rule_file = os.path.join(cfg.workingFolder.value, "bin", "context_rules.json")
                if not os.path.exists(rule_file):
                    os.makedirs(os.path.dirname(rule_file), exist_ok=True)
                    with open(rule_file, "w", encoding="utf-8") as rule_handle:
                        rule_handle.write("{}")
                self._log(f"Executando context_patcher: {file_contexts}")
                self._run_patch(contextpatch.main, source, file_contexts, rule_file)
                try:
                    new_rules = contextpatch.scan_context(file_contexts)
                    rules = JsonEdit(rule_file)
                    old_rules = rules.read() if os.path.exists(rule_file) else {}
                    rules.write(new_rules | old_rules)
                except Exception as error:  # noqa: BLE001
                    self._log(f"[AVISO] Não foi possível atualizar context_rules.json: {error}")
            else:
                self._log("[AVISO] context_patcher ativado, mas file_contexts não foi encontrado. Ignorando.")

        try:
            repaired = repair_erofs_symlinks(source)
        except (OSError, ValueError) as error:
            return False, f"Não foi possível reparar symlinks: {error}"
        if repaired:
            self._log(f"[INFO] {repaired} marcadores de symlink restaurados.")

        if os.path.exists(output):
            try:
                os.remove(output)
            except OSError as error:
                return False, f"Não foi possível sobrescrever a imagem de saída: {error}"

        command = build_mkfs_erofs_command(
            source,
            output,
            algorithm=opts["algorithm"],
            level=opts["level"],
            mount_point=opts.get("mount_point") or None,
            label=opts.get("label") or None,
            all_root=not fs_config,
            fs_config=fs_config or None,
            file_contexts=file_contexts or None,
            timestamp=opts.get("timestamp"),
            block_size=4096,
            cluster_size=opts.get("cluster_size"),
            fs_uuid=opts.get("fs_uuid") or None,
        )
        command[0] = os.path.join(MKFS_EROFS_BIN_DIR, "mkfs.erofs")
        if not os.path.exists(command[0]):
            command[0] = "mkfs.erofs"

        self._log("Comando: " + _format_command(command))
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        assert process.stdout is not None
        for line in process.stdout:
            cleaned = _clean_line(line)
            if cleaned:
                self._log(cleaned)
        return_code = process.wait()

        if return_code != 0:
            return False, f"mkfs.erofs terminou com código {return_code}."
        if not os.access(output, os.F_OK):
            return False, "mkfs.erofs não gerou a imagem de saída."
        return True, output


class MkfsErofsView(QWidget):
    """Compact, self-contained EROFS builder page."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("MkfsErofsView")
        self._worker: _ErofsBuildWorker | None = None
        self._timestamp = int(time.time())
        self._build_ui()
        self._connect_signals()
        self._restore_preset()
        self._autofill_project_paths()
        self.update_command_preview()
        self._append_log("INFO", "MKFS_EROFS pronto. Selecione as opções e clique em Build EROFS Image.")

    # -------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        # 1. 28px section header ------------------------------------------
        header = QFrame(self)
        header.setObjectName("MkfsHeader")
        header.setFixedHeight(28)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(10, 0, 10, 0)
        header_layout.setSpacing(8)
        header_label = QLabel(
            "MKFS_EROFS Builder | Compilador Avançado de Imagem EROFS (v6.1.0)", header)
        header_label.setObjectName("MkfsHeaderLabel")
        self.header_status = QLabel("Pronto", header)
        self.header_status.setObjectName("MkfsHeaderStatus")
        header_layout.addWidget(header_label)
        header_layout.addStretch(1)
        header_layout.addWidget(self.header_status)
        root.addWidget(header)

        # 2. Dense grid form ---------------------------------------------
        form_card = QFrame(self)
        form_card.setObjectName("MkfsFormCard")
        grid = QGridLayout(form_card)
        grid.setContentsMargins(12, 10, 12, 10)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        self.source_edit = QLineEdit(form_card)
        self.source_edit.setPlaceholderText("projects/<projeto>/extracted/system")
        self.source_browse = QPushButton("Procurar...", form_card)
        self.source_browse.setObjectName("BrowseButton")
        grid.addWidget(self._field("Diretório de Origem", self._row(self.source_edit, self.source_browse)),
                       0, 0)

        self.output_edit = QLineEdit(form_card)
        self.output_edit.setPlaceholderText("projects/<projeto>/output/system.img")
        self.output_browse = QPushButton("Procurar...", form_card)
        self.output_browse.setObjectName("BrowseButton")
        grid.addWidget(self._field("Arquivo de Saída (.img)", self._row(self.output_edit, self.output_browse)),
                       0, 1)

        self.compress_combo = QComboBox(form_card)
        for algorithm in ("lz4hc", "lz4", "lzma", "deflate", "none"):
            self.compress_combo.addItem(algorithm)
        self.compress_combo.setCurrentText("lz4hc")

        self.level_spin = QSpinBox(form_card)
        self.level_spin.setRange(1, 12)
        self.level_spin.setValue(9)
        self.level_slider = QSlider(Qt.Orientation.Horizontal, form_card)
        self.level_slider.setObjectName("CompressionSlider")
        self.level_slider.setRange(1, 12)
        self.level_slider.setValue(9)
        level_row = QHBoxLayout()
        level_row.setContentsMargins(0, 0, 0, 0)
        level_row.setSpacing(8)
        self.level_spin.setFixedWidth(58)
        level_row.addWidget(self.level_spin)
        level_row.addWidget(self.level_slider, 1)

        self.uuid_edit = QLineEdit(str(uuid.uuid4()), form_card)
        self.uuid_edit.setObjectName("UuidEdit")
        self.uuid_edit.setMaxLength(36)
        self.uuid_button = QPushButton("Gerar UUID", form_card)
        self.uuid_button.setObjectName("UuidButton")

        # Compression + UUID share one dense row, like the reference layout.
        identity_row = QHBoxLayout()
        identity_row.setContentsMargins(0, 0, 0, 0)
        identity_row.setSpacing(10)
        identity_row.addWidget(
            self._field("Algoritmo de Compressão", self.compress_combo), 2)
        identity_row.addWidget(
            self._field("Nível de Compressão", self._layout_widget(level_row)), 3)
        identity_row.addWidget(
            self._field("EROFS UUID", self._row(self.uuid_edit, self.uuid_button)), 5)
        grid.addLayout(identity_row, 1, 0, 1, 2)

        options_row = QHBoxLayout()
        options_row.setContentsMargins(0, 0, 0, 0)
        options_row.setSpacing(12)
        self.fspatch_check = QCheckBox("Ativar fspatch", form_card)
        self.fspatch_check.setChecked(True)
        self.context_check = QCheckBox("Aplicar context_patcher (SELinux)", form_card)
        self.context_check.setChecked(True)
        self.uuid_check = QCheckBox("Gravar UUID no Super Block (-U)", form_card)
        self.uuid_check.setChecked(True)
        self.cluster_label = QLabel("Cluster Size:", form_card)
        self.cluster_label.setObjectName("FieldLabel")
        self.cluster_combo = QComboBox(form_card)
        self.cluster_combo.addItems(["4096", "8192", "16384", "32768", "65536"])
        self.cluster_combo.setCurrentText("4096")
        options_row.addWidget(self.fspatch_check)
        options_row.addWidget(self.context_check)
        options_row.addWidget(self.uuid_check)
        options_row.addStretch(1)
        options_row.addWidget(self.cluster_label)
        options_row.addWidget(self.cluster_combo)
        grid.addLayout(options_row, 2, 0, 1, 2)

        root.addWidget(form_card)

        # 3. Live command preview ----------------------------------------
        preview_label = QLabel("Live Command Preview:", self)
        preview_label.setObjectName("SectionLabel")
        root.addWidget(preview_label)
        self.preview = QPlainTextEdit(self)
        self.preview.setObjectName("CommandPreview")
        self.preview.setReadOnly(True)
        self.preview.setFixedHeight(54)
        self.preview.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        root.addWidget(self.preview)

        # 4. Action bar ----------------------------------------------------
        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(8)
        self.build_button = QPushButton("Build EROFS Image", self)
        self.build_button.setObjectName("BuildButton")
        self.save_preset_button = QPushButton("Salvar Preset", self)
        self.save_preset_button.setObjectName("SecondaryButton")
        action_row.addWidget(self.build_button, 1)
        action_row.addWidget(self.save_preset_button, 0)
        root.addLayout(action_row)

        # 5. Logs ----------------------------------------------------------
        logs_header = QHBoxLayout()
        logs_header.setContentsMargins(0, 0, 0, 0)
        logs_header.setSpacing(8)
        logs_title = QLabel("▼  Logs", self)
        logs_title.setObjectName("LogsTitle")
        self.clear_log_button = QPushButton("Limpar", self)
        self.clear_log_button.setObjectName("LogClearButton")
        logs_header.addWidget(logs_title)
        logs_header.addStretch(1)
        logs_header.addWidget(self.clear_log_button)
        root.addLayout(logs_header)

        self.log_console = QPlainTextEdit(self)
        self.log_console.setObjectName("LogConsole")
        self.log_console.setReadOnly(True)
        self.log_console.setMaximumBlockCount(4000)
        root.addWidget(self.log_console, 1)

    @staticmethod
    def _row(*widgets) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        for index, widget in enumerate(widgets):
            layout.addWidget(widget, 1 if index == 0 else 0)
        return container

    @staticmethod
    def _layout_widget(layout) -> QWidget:
        container = QWidget()
        container.setLayout(layout)
        return container

    @staticmethod
    def _field(text: str, field: QWidget) -> QWidget:
        container = QWidget()
        box = QVBoxLayout(container)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(4)
        label = QLabel(text, container)
        label.setObjectName("FieldLabel")
        box.addWidget(label)
        box.addWidget(field)
        return container

    def _connect_signals(self) -> None:
        self.source_browse.clicked.connect(self._browse_source)
        self.output_browse.clicked.connect(self._browse_output)
        self.uuid_button.clicked.connect(lambda: self.uuid_edit.setText(str(uuid.uuid4())))
        self.build_button.clicked.connect(self.build_image)
        self.save_preset_button.clicked.connect(self.save_preset)
        self.clear_log_button.clicked.connect(self.log_console.clear)

        self.source_edit.textChanged.connect(self.update_command_preview)
        self.output_edit.textChanged.connect(self.update_command_preview)
        self.uuid_edit.textChanged.connect(self.update_command_preview)
        self.cluster_combo.currentTextChanged.connect(self.update_command_preview)
        self.fspatch_check.stateChanged.connect(self.update_command_preview)
        self.context_check.stateChanged.connect(self.update_command_preview)
        self.uuid_check.stateChanged.connect(self.update_command_preview)

        self.compress_combo.currentTextChanged.connect(self._on_algorithm_changed)
        self.level_spin.valueChanged.connect(self._on_spin_changed)
        self.level_slider.valueChanged.connect(self._on_slider_changed)

    # ------------------------------------------------------------- behaviour
    def _on_algorithm_changed(self, algorithm: str) -> None:
        low, high = EROF_SLIDER_RANGES.get(algorithm, (0, 12))
        if algorithm == "lz4hc":
            low, high = 1, 12
        enabled = algorithm not in ("lz4", "none")
        self.level_spin.setEnabled(enabled)
        self.level_slider.setEnabled(enabled)
        if enabled:
            low = max(1, low)
            high = max(low, high)
            self.level_spin.setRange(low, high)
            self.level_slider.setRange(low, high)
        self.update_command_preview()

    def _on_spin_changed(self, value: int) -> None:
        if self.level_slider.value() != value:
            self.level_slider.setValue(value)
        self.update_command_preview()

    def _on_slider_changed(self, value: int) -> None:
        if self.level_spin.value() != value:
            self.level_spin.setValue(value)
        self.update_command_preview()

    def _browse_source(self) -> None:
        start = self.source_edit.text().strip() or cfg.workingFolder.value
        folder = QFileDialog.getExistingDirectory(self, "Selecionar Diretório de Origem", start)
        if not folder:
            return
        self.source_edit.setText(folder)
        if not self.output_edit.text().strip():
            name = os.path.basename(os.path.normpath(folder)) or "image"
            self.output_edit.setText(os.path.join(os.path.dirname(folder), "output", f"{name}.img"))

    def _browse_output(self) -> None:
        source = self.source_edit.text().strip()
        name = os.path.basename(os.path.normpath(source)) if source else "image"
        start = self.output_edit.text().strip()
        if not start:
            parent = os.path.dirname(source) if source else cfg.workingFolder.value
            start = os.path.join(parent, "output", f"{name}.img")
        path, _ = QFileDialog.getSaveFileName(
            self, "Selecionar Arquivo de Saída", start, "IMG (*.img);;Todos os arquivos (*)")
        if path:
            self.output_edit.setText(path)

    def _partition_name(self) -> str:
        source = self.source_edit.text().strip().rstrip("/\\")
        return os.path.basename(source) or "system"

    def _metadata_paths(self) -> tuple[str, str]:
        """Find the Android fs_config / file_contexts for the selected folder."""
        source = os.path.abspath(self.source_edit.text().strip() or ".")
        name = self._partition_name()
        config_dirs = [
            os.path.join(os.path.dirname(source), "config"),
            os.path.join(os.path.dirname(os.path.dirname(source)), "config"),
        ]
        project = cfg.currentProjectName.value
        if project:
            config_dirs.append(os.path.join(cfg.workingFolder.value, project, "config"))
        seen = set()
        fs_config = file_contexts = ""
        for config_dir in config_dirs:
            if config_dir in seen:
                continue
            seen.add(config_dir)
            candidate = os.path.join(config_dir, f"{name}_fs_config")
            if not fs_config and os.path.isfile(candidate):
                fs_config = candidate
            candidate = os.path.join(config_dir, f"{name}_file_contexts")
            if not file_contexts and os.path.isfile(candidate):
                file_contexts = candidate
        return fs_config, file_contexts

    def _project_paths(self) -> tuple[str, str]:
        project = cfg.currentProjectName.value
        if not project:
            return "", ""
        work = os.path.join(cfg.workingFolder.value, project)
        source = ""
        for relative in ("extracted/system", "system", "extracted/vendor", "vendor"):
            candidate = os.path.join(work, relative)
            if os.path.isdir(candidate):
                source = candidate
                break
        if not source and os.path.isdir(work):
            source = work
        if not source:
            return "", ""
        name = os.path.basename(os.path.normpath(source)) or "system"
        return source, os.path.join(work, "output", f"{name}.img")

    def _autofill_project_paths(self) -> None:
        if self.source_edit.text().strip() or self.output_edit.text().strip():
            return
        source, output = self._project_paths()
        if source:
            self.source_edit.setText(source)
            self.output_edit.setText(output)

    # --------------------------------------------------------------- preview
    def _options(self) -> dict:
        source = self.source_edit.text().strip()
        fs_config, file_contexts = self._metadata_paths() if source else ("", "")
        name = self._partition_name()
        return {
            "source": source,
            "output": self.output_edit.text().strip(),
            "algorithm": self.compress_combo.currentText(),
            "level": self.level_spin.value(),
            "fs_uuid": self.uuid_edit.text().strip() if self.uuid_check.isChecked() else "",
            "cluster_size": int(self.cluster_combo.currentText()),
            "fspatch": self.fspatch_check.isChecked(),
            "contextpatch": self.context_check.isChecked(),
            "fs_config": fs_config,
            "file_contexts": file_contexts,
            "mount_point": f"/{name}",
            "label": name[:15],
            "timestamp": self._timestamp,
        }

    def update_command_preview(self, *_args) -> None:
        options = self._options()
        source = options["source"]
        output = options["output"]
        if not source or not output:
            self.preview.setPlainText("# Selecione o diretório de origem e o arquivo de saída.")
            return
        try:
            command = build_mkfs_erofs_command(
                source,
                output,
                algorithm=options["algorithm"],
                level=options["level"],
                mount_point=options["mount_point"],
                label=options["label"],
                all_root=not options["fs_config"],
                fs_config=options["fs_config"] or None,
                file_contexts=options["file_contexts"] or None,
                timestamp=options["timestamp"],
                block_size=4096,
                cluster_size=options["cluster_size"],
                fs_uuid=options["fs_uuid"] or None,
            )
        except Exception as error:  # noqa: BLE001 - shown in the preview
            self.preview.setPlainText(f"# {error}")
            return
        # Show the bundled binary exactly as it will be executed.
        binary = os.path.join(MKFS_EROFS_BIN_DIR, "mkfs.erofs")
        command[0] = binary if os.path.exists(binary) else "mkfs.erofs"
        self.preview.setPlainText(_format_command(command))

    # ------------------------------------------------------------------ build
    def build_image(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        options = self._options()
        if not os.path.isdir(options["source"]):
            self._append_log("ERRO", "Diretório de origem inválido.")
            return
        if not options["output"]:
            self._append_log("ERRO", "Arquivo de saída não informado.")
            return
        if erofs_output_inside_source(options["source"], options["output"]):
            self._append_log("ERRO", "A imagem de saída não pode ficar dentro da pasta de origem.")
            return

        self._timestamp = int(time.time())
        options["timestamp"] = self._timestamp
        self.update_command_preview()
        self._append_log("INFO", "Iniciando compilação...")
        self.header_status.setText("Compilando…")
        self.build_button.setEnabled(False)
        self.build_button.setText("Compilando…")

        self._worker = _ErofsBuildWorker(options, self)
        self._worker.log_line.connect(self._append_worker_line)
        self._worker.build_finished.connect(self._on_build_finished)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.start()

    def _on_build_finished(self, success: bool, message: str) -> None:
        if success:
            self.header_status.setText("Concluído")
            self._append_log("SUCESSO", f"Imagem gerada: {message}")
        else:
            self.header_status.setText("Falhou")
            self._append_log("ERRO", message)
        self.build_button.setEnabled(True)
        self.build_button.setText("Build EROFS Image")

    def _on_worker_finished(self) -> None:
        worker, self._worker = self._worker, None
        if worker is not None:
            worker.deleteLater()

    # ------------------------------------------------------------------- logs
    def _append_worker_line(self, line: str) -> None:
        stamp = time.strftime("%H:%M:%S")
        self.log_console.appendPlainText(f"[{stamp}] {_clean_line(line)}")

    def _append_log(self, level: str, message: str) -> None:
        stamp = time.strftime("%H:%M:%S")
        self.log_console.appendPlainText(f"[{stamp}] [{level}] {message}")

    # ----------------------------------------------------------------- preset
    def _preset(self) -> dict:
        return {
            "source": self.source_edit.text().strip(),
            "output": self.output_edit.text().strip(),
            "algorithm": self.compress_combo.currentText(),
            "level": self.level_spin.value(),
            "uuid": self.uuid_edit.text().strip(),
            "cluster": self.cluster_combo.currentText(),
            "fspatch": self.fspatch_check.isChecked(),
            "contextpatch": self.context_check.isChecked(),
            "write_uuid": self.uuid_check.isChecked(),
        }

    def save_preset(self) -> None:
        cfg.set(cfg.mkfsErofsPreset, json.dumps(self._preset()))
        self._append_log("SUCESSO", "Preset salvo nas configurações.")

    def _restore_preset(self) -> None:
        raw = (cfg.mkfsErofsPreset.value or "").strip()
        if not raw:
            return
        try:
            preset = json.loads(raw)
        except (TypeError, ValueError):
            return
        if preset.get("source"):
            self.source_edit.setText(preset["source"])
        if preset.get("output"):
            self.output_edit.setText(preset["output"])
        if preset.get("algorithm"):
            self.compress_combo.setCurrentText(preset["algorithm"])
        if preset.get("level") is not None:
            self.level_spin.setValue(int(preset["level"]))
            self.level_slider.setValue(int(preset["level"]))
        if preset.get("uuid"):
            self.uuid_edit.setText(preset["uuid"])
        if preset.get("cluster"):
            self.cluster_combo.setCurrentText(str(preset["cluster"]))
        self.fspatch_check.setChecked(bool(preset.get("fspatch", True)))
        self.context_check.setChecked(bool(preset.get("contextpatch", True)))
        self.uuid_check.setChecked(bool(preset.get("write_uuid", True)))
