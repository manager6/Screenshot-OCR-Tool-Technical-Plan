# -*- coding: utf-8 -*-
"""系统托盘图标模块。

基于 pystray 实现 Windows 系统托盘常驻，提供右键菜单（手动识别、
暂停/恢复、打开设置、关于、退出），并支持三种托盘图标状态切换。
"""

import logging
import os
import subprocess
import threading
from typing import Callable, Optional

from config import ConfigManager
from notifier import Notifier
from utils import get_resource_path

logger = logging.getLogger(__name__)

# 图标文件路径常量
_ICON_NORMAL = "assets/icon.ico"
_ICON_LOADING = "assets/icon_loading.ico"
_ICON_ERROR = "assets/icon_error.ico"


class TrayIcon:
    """系统托盘图标管理器。

    封装 pystray 的图标创建、菜单构建和状态切换。程序主线程交由
    pystray.run() 阻塞，所有业务逻辑通过回调解耦。

    Attributes:
        config: 配置管理器。
        notifier: 系统通知器。
    """

    def __init__(
        self,
        config: ConfigManager,
        notifier: Notifier,
        on_recognize: Callable[[], None],
        on_pause_toggle: Callable[[bool], None],
        on_exit: Callable[[], None],
    ) -> None:
        """初始化托盘图标。

        Args:
            config: ConfigManager 实例。
            notifier: 系统通知器。
            on_recognize: "识别一次" 菜单项的回调。
            on_pause_toggle: 暂停/恢复快捷键的回调（参数为是否暂停）。
            on_exit: "退出" 菜单项的回调。
        """
        self.config: ConfigManager = config
        self.notifier: Notifier = notifier
        self.on_recognize: Callable[[], None] = on_recognize
        self.on_pause_toggle: Callable[[bool], None] = on_pause_toggle
        self.on_exit: Callable[[], None] = on_exit

        self._paused: bool = False
        self._tray: Optional[object] = None
        self._icon_normal: Optional[object] = None
        self._icon_loading: Optional[object] = None
        self._icon_error: Optional[object] = None

    # ------------------------------------------------------------------
    # 公开 API
    # ------------------------------------------------------------------

    def run(self) -> None:
        """启动系统托盘（阻塞当前线程）。

        加载图标、构建菜单，然后将当前线程交给 pystray.Icon.run()。
        """
        self._load_icons()
        menu = self._build_menu()
        tray_title = "截图OCR"

        try:
            import pystray  # type: ignore[import-untyped]
        except ImportError:
            logger.error("pystray 未安装，无法启动系统托盘")
            return

        self._tray = pystray.Icon(
            name="ScreenOCR",
            title=tray_title,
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
        self._set_icon(_ICON_NORMAL, "normal")

    def set_state_loading(self) -> None:
        """切换为识别中状态图标。"""
        self._set_icon(_ICON_LOADING, "loading")

    def set_state_error(self) -> None:
        """切换为错误状态图标。"""
        self._set_icon(_ICON_ERROR, "error")

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------

    def _load_icons(self) -> None:
        """加载所有图标文件。"""
        try:
            from PIL import Image as PILImage
        except ImportError:
            logger.error("Pillow 未安装")
            return

        for state_name, path in [
            ("normal", _ICON_NORMAL),
            ("loading", _ICON_LOADING),
            ("error", _ICON_ERROR),
        ]:
            try:
                icon_path = get_resource_path(path)
                if os.path.exists(icon_path):
                    img = PILImage.open(icon_path)
                    if state_name == "normal":
                        self._icon_normal = img
                    elif state_name == "loading":
                        self._icon_loading = img
                    else:
                        self._icon_error = img
                else:
                    logger.warning("图标文件不存在: %s", icon_path)
            except Exception as exc:
                logger.warning("加载图标 %s 失败: %s", path, exc)

        # 若某个图标加载失败，使用已成功加载的图标作为后备
        if self._icon_normal is None:
            # 创建一个最小的占位图标（32x32 蓝色方块）
            try:
                from PIL import Image as PILImage

                placeholder = PILImage.new("RGB", (32, 32), color=(66, 133, 244))
                self._icon_normal = placeholder
            except Exception:
                pass
        if self._icon_loading is None:
            self._icon_loading = self._icon_normal
        if self._icon_error is None:
            self._icon_error = self._icon_normal

    def _build_menu(self):
        """构建右键菜单。

        Returns:
            pystray.Menu 实例。
        """
        try:
            import pystray  # type: ignore[import-untyped]
        except ImportError:
            return None

        return pystray.Menu(
            pystray.MenuItem(
                "识别一次",
                self._on_recognize_click,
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

    def _on_recognize_click(self, icon, item) -> None:  # type: ignore[no-untyped-def]
        """手动触发一次识别。"""
        threading.Thread(target=self.on_recognize, daemon=True).start()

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
            "截图 → 快捷键 → 识别 → 粘贴\n"
            "版本: 1.0.0\n"
            "基于 PaddleOCR",
        )

    def _on_exit_click(self, icon, item) -> None:  # type: ignore[no-untyped-def]
        """退出程序。"""
        self.on_exit()
        self.stop()

    def _set_icon(self, icon_path: str, state_name: str) -> None:
        """切换托盘图标。

        Args:
            icon_path: 图标资源相对路径。
            state_name: 状态名称（用于日志）。
        """
        if self._tray is None:
            return
        icon_attr = None
        if state_name == "normal":
            icon_attr = self._icon_normal
        elif state_name == "loading":
            icon_attr = self._icon_loading
        elif state_name == "error":
            icon_attr = self._icon_error

        if icon_attr is None:
            return
        try:
            self._tray.icon = icon_attr
            logger.debug("托盘图标切换为: %s", state_name)
        except Exception as exc:
            logger.warning("切换托盘图标失败: %s", exc)
