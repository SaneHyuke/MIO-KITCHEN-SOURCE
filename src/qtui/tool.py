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
import logging
import os
import pathlib
import platform
import subprocess
import sys
import threading

if sys.platform == "win32":
    try:
        import win32api  # noqa: F401
    except ImportError:
        # qfluentwidgets pulls in qframelesswindow, which imports pywin32
        # modules at import time on Windows. If a frozen build is missing
        # pywin32, register placeholders instead of crashing at startup.
        import types

        class _Win32StubValue(int):
            """Behaves both like a constant (0) and a callable (returns 0)."""

            def __call__(self, *args, **kwargs):
                return 0

        for _win32_name in ("win32api", "win32con", "win32gui", "win32print"):
            if _win32_name in sys.modules:
                continue
            _win32_module = types.ModuleType(_win32_name)
            _win32_module.__getattr__ = lambda attribute: _Win32StubValue(0)
            sys.modules[_win32_name] = _win32_module
        print("Warning: pywin32 is not available, using limited Windows integration.")

from PySide6.QtCore import QEvent, Qt, QSize, QTranslator, QObject, QTimer
from PySide6.QtGui import QIcon, QGuiApplication
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from qfluentwidgets import (NavigationItemPosition, SplashScreen, FluentIcon as FIF, FluentWindow)

from src.core.utils import prog_path, tool_self
from src.core.utils import tool_log
from src.qtui.about import AboutPage
from src.qtui.apk_manager import ApkManagerPage
from src.qtui.connect import ConnectPage
from src.qtui.home import HomePage
from src.qtui.material_theme import apply_material_theme
from src.qtui.mkfs_erofs_view import MkfsErofsView
from src.qtui.plugins import PluginPage
from src.qtui.projects import ProjectsPage
from src.qtui.settings import SettingsPage
from src.qtui.settings_cfg import cfg
is_pro = False
try:
    from src.pro.sn import v as verify

    is_pro = True
except ImportError:
    verify = None
    is_pro = False
if is_pro:
    from src.pro.active_ui import Active
pyi_splash_available = False
if platform.system() != 'Darwin':
    try:
        import pyi_splash

        pyi_splash.update_text('Loading ...')
        pyi_splash_available = True
    except ModuleNotFoundError:
        ...
class LazyPage(QWidget):
    """Host a heavy page and build it only when it is first needed."""

    def __init__(self, object_name: str, factory, parent=None):
        super().__init__(parent)
        self.setObjectName(object_name)
        self._factory = factory
        self._content = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

    def is_loaded(self) -> bool:
        return self._content is not None

    def content(self):
        if self._content is None:
            self._content = self._factory()
            self.layout().addWidget(self._content)
        return self._content

    def showEvent(self, event):
        self.content()
        super().showEvent(event)

    def __getattr__(self, name):
        # Delegate page APIs (e.g. stop_server) to the real page, but never
        # force a lazy page to be built just for an internal Qt attribute.
        if name.startswith("_") or "_factory" not in self.__dict__:
            raise AttributeError(name)
        return getattr(self.content(), name)


class MainWindow(FluentWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MIO KITCHEN")
        # Keep the shell close to the compact reference layout: a slim title
        # bar and a rail that stays readable when expanded without consuming
        # half of the workspace.
        self.titleBar.setFixedHeight(40)
        self.widgetLayout.setContentsMargins(0, 40, 0, 0)
        self.setMinimumSize(900, 600)
        self.navigationInterface.setExpandWidth(176)
        self.navigationInterface.setMinimumExpandWidth(720)
        self._resize_on_wayland = (
            sys.platform.startswith("linux")
            and QGuiApplication.platformName() == "wayland"
        )
        self.setWindowIcon(QIcon('icon.ico'))

        # Create splash screen with error handling
        try:
            self.splashScreen = SplashScreen(self.windowIcon(), self)
            self.splashScreen.setIconSize(QSize(140, 140))
        except Exception as e:
            # If splash screen fails due to opacity, just continue
            print(f"Warning: SplashScreen creation skipped ({e})")
            self.splashScreen = None
        
        # 设置窗口大小 (show only after the pages are ready)
        self.resize(1180, 760)

        # 窗口居中显示
        self.center()

        # Install event filter on title bar for dragging
        self.translator = QTranslator()
        # 创建页面 (heavy pages are built lazily on first use)
        self.home_page = HomePage()
        self.project_page = ProjectsPage()
        self.mkfs_erofs_page = LazyPage("MkfsErofsView", MkfsErofsView)
        self.plugin_page = LazyPage("PluginPage", PluginPage)
        self.connect_page = LazyPage(
            "ConnectPage", lambda: ConnectPage(projectPage=self.project_page))
        self.apk_manager = LazyPage("ApkManagerPage", ApkManagerPage)
        self.about_page = LazyPage("AboutPage", AboutPage)
        self.settings_page = LazyPage("SettingsPage", SettingsPage)


        # 初始化导航
        self.initNavigation()
        self.home_page.openTool.connect(self._open_quick_tool)
        self.home_page.romDropped.connect(self._open_dropped_files)
        cfg.language.valueChanged.connect(self.load_language)
        panel = self.project_page.build_project_section(self.titleBar)
        self.titleBar.layout().insertWidget(1, panel, alignment=Qt.AlignmentFlag.AlignCenter)
        self.project_page.refresh_projects()

        # Start the connect server shortly after the window is visible so the
        # startup path stays fast.
        self._connect_timer = QTimer(self)
        self._connect_timer.setSingleShot(True)
        self._connect_timer.timeout.connect(self.connect_page.content)
        self._connect_timer.start(1200)

        # Finish splash screen if it was created
        if self.splashScreen:
            self.splashScreen.finish()
        if is_pro:
            if cfg.activeCode.value:
                verify.verify(cfg.activeCode.value)
            if not verify.state:
                Active(verify, self).gui()

    def eventFilter(self, watched, event):
        if (
            not getattr(self, "_resize_on_wayland", False)
            or event.type()
            not in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress)
        ):
            return super().eventFilter(watched, event)

        if (
            not self._isResizeEnabled
            or not isinstance(watched, QWidget)
            or watched.window() is not self
        ):
            return False

        # Wayland does not expose a reliable global window position; use widget-local
        # coordinates so resize hit testing works consistently across platforms.
        pos = watched.mapTo(self, event.position().toPoint())
        edges = Qt.Edge(0)
        border = self.BORDER_WIDTH
        if pos.x() < border:
            edges |= Qt.Edge.LeftEdge
        if pos.x() >= self.width() - border:
            edges |= Qt.Edge.RightEdge
        if pos.y() < border:
            edges |= Qt.Edge.TopEdge
        if pos.y() >= self.height() - border:
            edges |= Qt.Edge.BottomEdge

        if event.type() == QEvent.Type.MouseMove:
            if self.windowState() != Qt.WindowState.WindowNoState:
                self.setCursor(Qt.CursorShape.ArrowCursor)
            elif edges in (
                Qt.Edge.LeftEdge | Qt.Edge.TopEdge,
                Qt.Edge.RightEdge | Qt.Edge.BottomEdge,
            ):
                self.setCursor(Qt.CursorShape.SizeFDiagCursor)
            elif edges in (
                Qt.Edge.RightEdge | Qt.Edge.TopEdge,
                Qt.Edge.LeftEdge | Qt.Edge.BottomEdge,
            ):
                self.setCursor(Qt.CursorShape.SizeBDiagCursor)
            elif edges & (Qt.Edge.TopEdge | Qt.Edge.BottomEdge):
                self.setCursor(Qt.CursorShape.SizeVerCursor)
            elif edges & (Qt.Edge.LeftEdge | Qt.Edge.RightEdge):
                self.setCursor(Qt.CursorShape.SizeHorCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
        elif (
            edges
            and event.button() == Qt.MouseButton.LeftButton
            and self.windowState() == Qt.WindowState.WindowNoState
        ):
            handle = self.windowHandle()
            if handle and handle.startSystemResize(edges):
                return True

        return False

    def load_language(self):
        app = QApplication.instance()
        if self.translator.load(cfg.language.value, os.path.join(prog_path, 'bin', 'languages')):
            if not app:
                return
            app.installTranslator(self.translator)


    def center(self):
        desktop = QGuiApplication.primaryScreen().availableGeometry()
        screen_width = desktop.width()
        screen_height = desktop.height()
        x = (screen_width - self.width()) // 2
        y = (screen_height - self.height()) // 2
        self.move(x, y)

    def _open_quick_tool(self, _key: str):
        self.switchTo(self.project_page)

    def _open_dropped_files(self, paths):
        self.switchTo(self.project_page)
        self.project_page.dndfile(paths)

    def initNavigation(self):
        # 添加导航项
        self.addSubInterface(self.home_page, FIF.HOME, self.tr('Overview'))
        self.addSubInterface(self.project_page, FIF.DOCUMENT, self.tr('ROM Workspace'))
        self.addSubInterface(self.mkfs_erofs_page, FIF.ZIP_FOLDER, self.tr('MKFS_EROFS'))
        self.addSubInterface(self.plugin_page, FIF.APPLICATION, self.tr('Plugins'))
        self.addSubInterface(self.connect_page, FIF.CONNECT, self.tr('Connect'))
        self.addSubInterface(self.apk_manager, FIF.DEVELOPER_TOOLS, self.tr('ApkManager'))
        self.addSubInterface(self.settings_page, FIF.SETTING, self.tr("Settings"))
        self.addSubInterface(self.about_page, FIF.INFO, self.tr('About'), NavigationItemPosition.BOTTOM)

        # 默认显示主页
        self.switchTo(self.home_page)

    def restart(self):
        if self.connect_page.is_loaded():
            if not self.connect_page.stop_server():
                return
            if not self.connect_page.stop_mcp_server():
                return

        argv = [sys.executable]
        try:
            needs_script = not pathlib.Path(tool_self).samefile(pathlib.Path(argv[0]))
        except OSError:
            needs_script = True
        if needs_script:
            # only needed when running within a Python intepreter
            argv.append(tool_self)
        argv.extend(sys.argv[1:])

        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except (OSError, ValueError):
            pass
        subprocess.Popen(argv)
        # Exit without tearing down the Qt object tree in this process:
        # destroying QApplication here crashed inside Qt on Linux.
        os._exit(0)

    def closeEvent(self, event):
        if self.connect_page.is_loaded():
            self.connect_page.stop_server()
            self.connect_page.stop_mcp_server()
        super().closeEvent(event)


def __init__qt(args):
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps)

    app = QApplication(args)
    translator = QTranslator()
    if translator.load(cfg.language.value, os.path.join(prog_path, 'bin', 'languages')):
        app.installTranslator(translator)

    # Material 3 Expressive (Android 17) is the default visual language and
    # stays in sync whenever the user switches between light and dark mode.
    apply_material_theme()
    cfg.themeChanged.connect(apply_material_theme)

    os.makedirs(os.path.dirname(tool_log), exist_ok=True)
    logging.basicConfig(level=logging.DEBUG, format='%(levelname)s:%(asctime)s:%(filename)s:%(name)s:%(message)s',
                        filename=tool_log, filemode='w')
    window = MainWindow()
    window.load_language()
    cfg.language.valueChanged.connect(window.restart)
    window.show()
    if pyi_splash_available:
        pyi_splash.close()
    sys.exit(app.exec())


init = __init__qt
if __name__ == '__main__':
    init(sys.argv)
