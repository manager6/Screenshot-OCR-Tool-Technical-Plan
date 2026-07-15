# -*- coding: utf-8 -*-
"""系统托盘图标模块。

基于 pystray 实现 Windows 系统托盘常驻，提供右键菜单（截图识别、
暂停/恢复、打开设置、关于、退出），并支持四种托盘图标状态切换。

v2: 菜单项"识别一次"→"截图识别"，新增截图状态图标。
"""

import logging
import os
import subprocess
import threading
from typing import Callable, Optional

from PIL import Image as PILImage

from config import ConfigManager
from notifier import Notifier
from utils import get_resource_path

logger = logging.getLogger(__name__)

_ICON_NORMAL = "assets/icon.ico"
_ICON_SCREENSHOT = "assets/icon_screenshot.ico"
_ICON_LOADING = "assets/icon_loading.ico"
_ICON_ERROR = "assets/icon_error.ico"


class TrayIcon:
    """系统托盘图标管理器。

    封装 pystray 的图标创建、菜单构建和状态切换。

    Attributes:
        config: 配置管理器。
        notifier: 系统通知器。
    """

    def __init__(
        self,
        config: ConfigManager,
        notifier: Notifier,
        on_screenshot: Callable[[], None],
        on_pause_toggle: Callable[[bool], None],
        on_exit: Callable[[], None],
    ) -> None:
        """初始化托盘图标。

        Args:
            config: ConfigManager 实例。
            notifier: 系统通知器。
            on_screenshot: "截图识别" 菜单项的回调。
            on_pause_toggle: 暂停/恢复快捷键的回调（参数为是否暂停）。
            on_exit: "退出" 菜单项的回调。
        """
        self.config: ConfigManager = config
        self.notifier: Notifier = notifier
        self.on_screenshot: Callable[[], None] = on_screenshot
        self.on_pause_toggle: Callable[[bool], None] = on_pause_toggle
        self.on_exit: Callable[[], None] = on_exit

        self._paused: bool = False
        self._tray: Optional[object] = None
        self._icon_normal: Optional[PILImage.Image] = None
        self._icon_screenshot: Optional[PILImage.Image] = None
        self._icon_loading: Optional[PILImage.Image] = None
        self._icon_error: Optional[PILImage.Image] = None

    # ------------------------------------------------------------------
    # 公开 API
    # ------------------------------------------------------------------

    def run(self) -> None:
        """启动系统托盘（阻塞当前线程）。"""
        self._load_icons()
        menu = self._build_menu()

        try:
            import pystray  # type: ignore[import-untyped]
        except ImportError:
            logger.error("pystray 未安装，无法启动系统托盘")
            return

        self._tray = pystray.Icon(
            name="ScreenOCR",
            title="截图OCR",
            icon=self._icon_normal,
            menu=menu,
        )

        logger.info("系统托盘已启动")
        try:
            self._tray.run()
        except Exception as exc:
            logger.error("系统托盘运行异常: %s", exc, exc_info=True)

    def stop(self) -> None:
        """停止系统托盘图标。"""
        try:
            if self._tray is not None:
                self._tray.stop()
                logger.info("系统托盘已停止")
        except Exception as exc:
            logger.error("停止系统托盘时异常: %s", exc)

    def set_state_normal(self) -> None:
        """切换为正常状态图标。"""
        self._set_icon(self._icon_normal, "normal")

    def set_state_screenshot(self) -> None:
        """切换为截图模式图标。"""
        self._set_icon(self._icon_screenshot, "screenshot")

    def set_state_loading(self) -> None:
        """切换为识别中状态图标。"""
        self._set_icon(self._icon_loading, "loading")

    def set_state_error(self) -> None:
        """切换为错误状态图标。"""
        self._set_icon(self._icon_error, "error")

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------

    def _load_icons(self) -> None:
        """加载所有图标文件。"""
        icons = {
            "normal": (_ICON_NORMAL, "_icon_normal"),
            "screenshot": (_ICON_SCREENSHOT, "_icon_screenshot"),
            "loading": (_ICON_LOADING, "_icon_loading"),
            "error": (_ICON_ERROR, "_icon_error"),
        }

        for _name, (path, attr) in icons.items():
            try:
                icon_path = get_resource_path(path)
                if os.path.exists(icon_path):
                    setattr(self, attr, PILImage.open(icon_path))
                else:
                    logger.warning("图标文件不存在: %s", icon_path)
            except Exception as exc:
                logger.warning("加载图标 %s 失败: %s", path, exc)

        # 创建占位图标作为后备
        if self._icon_normal is None:
            try:
                placeholder = PILImage.new("RGB", (32, 32), color=(66, 133, 244))
                self._icon_normal = placeholder
            except Exception:
                pass
        if self._icon_screenshot is None:
            self._icon_screenshot = self._icon_normal
        if self._icon_loading is None:
            self._icon_loading = self._icon_normal
        if self._icon_error is None:
            self._icon_error = self._icon_normal

    def _build_menu(self):
        """构建右键菜单。"""
        try:
            import pystray  # type: ignore[import-untyped]
        except ImportError:
            return None

        return pystray.Menu(
            pystray.MenuItem(
                "截图识别",
                self._on_screenshot_click,
                default=True,
            ),
            pystray.MenuItem(
                "暂停快捷键",
                self._on_pause_toggle_click,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "设置",
                self._on_open_settings,
            ),
            pystray.MenuItem(
                "关于",
                self._on_about,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "退出",
                self._on_exit_click,
            ),
        )

    # ------------------------------------------------------------------
    # 菜单事件回调
    # ------------------------------------------------------------------

    def _on_screenshot_click(self, icon, item) -> None:  # type: ignore[no-untyped-def]
        """手动触发截图识别。"""
        threading.Thread(target=self.on_screenshot, daemon=True).start()

    def _on_pause_toggle_click(self, icon, item) -> None:  # type: ignore[no-untyped-def]
        """切换暂停/恢复状态。"""
        self._paused = not self._paused
        self.on_pause_toggle(self._paused)

    def _on_open_settings(self, icon, item) -> None:  # type: ignore[no-untyped-def]
        """用默认程序打开配置文件。"""
        config_path = self.config.config_path
        try:
            os.startfile(config_path)  # type: ignore[attr-defined]
        except Exception:
            try:
                subprocess.Popen(["notepad.exe", config_path])
            except Exception as exc:
                logger.error("无法打开配置文件: %s", exc)
                self.notifier.notify_info("截图OCR", "无法打开配置文件")

    def _on_about(self, icon, item) -> None:  # type: ignore[no-untyped-def]
        """显示关于信息。"""
        self.notifier.notify_info(
            "截图OCR",
            "Alt+A 截图 → 选框 → 识别 → 粘贴\n"
            "版本: 2.0.0\n"
            "基于 EasyOCR",
        )

    def _on_exit_click(self, icon, item) -> None:  # type: ignore[no-untyped-def]
        """退出程序。"""
        self.on_exit()
        self.stop()

    def _set_icon(self, icon: Optional[PILImage.Image], state_name: str) -> None:
        """切换托盘图标。"""
        if self._tray is None or icon is None:
            return
        try:
            self._tray.icon = icon
            logger.debug("托盘图标切换为: %s", state_name)
        except Exception as exc:
            logger.warning("切换托盘图标失败: %s", exc)
