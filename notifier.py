# -*- coding: utf-8 -*-
"""系统通知模块。

封装 plyer 库的系统 Toast 通知，为各个场景提供预定义的通知方法。
通知失败时静默忽略，不影响主流程。
"""

import logging
import threading
from typing import Optional

logger = logging.getLogger(__name__)

# 通知显示时长（秒）
_TOAST_DURATION: float = 3.0


class Notifier:
    """Windows Toast 通知封装。

    所有通知方法均不抛出异常：底层调用失败时仅记录日志，静默返回。

    Attributes:
        app_name: 通知标题中的应用名称。
        icon_path: 通知图标的绝对路径（可选）。
    """

    def __init__(
        self,
        app_name: str = "截图OCR",
        icon_path: Optional[str] = None,
    ) -> None:
        """初始化通知器。

        Args:
            app_name: 通知中显示的应用名称。
            icon_path: 通知图标路径。
        """
        self.app_name: str = app_name
        self.icon_path: Optional[str] = icon_path
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # 预定义通知场景（与 FR-013 保持一致）
    # ------------------------------------------------------------------

    def notify_success(self, char_count: int) -> None:
        """识别成功通知。

        Args:
            char_count: 识别的字符总数。
        """
        self._notify("文字已复制到剪贴板", f"共 {char_count} 字")

    def notify_no_text(self) -> None:
        """识别为空通知。"""
        self._notify("未识别到文字", "请检查截图内容")

    def notify_no_image(self) -> None:
        """剪贴板无图片通知。"""
        self._notify("请先截图", "使用 Win+Shift+S 截图后再试")

    def notify_already_text(self) -> None:
        """剪贴板已是文字通知。"""
        self._notify("剪贴板中已是文字", "无需识别")

    def notify_timeout(self) -> None:
        """识别超时通知。"""
        self._notify("识别超时", "请重试")

    def notify_init_failed(self) -> None:
        """OCR 引擎初始化失败通知。"""
        self._notify("OCR引擎加载失败", "请检查安装")

    def notify_hotkey_conflict(self, fallback: str) -> None:
        """快捷键冲突通知。

        Args:
            fallback: 备用快捷键。
        """
        self._notify(
            "快捷键已被占用",
            f"已自动切换为 {fallback}",
        )

    def notify_info(self, title: str, message: str) -> None:
        """通用信息通知。

        Args:
            title: 通知标题。
            message: 通知正文。
        """
        self._notify(title, message)

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------

    def _notify(self, title: str, message: str) -> None:
        """在后台线程中发送系统通知。

        通知失败时仅记录日志，不抛出异常。
        """
        try:
            threading.Thread(
                target=self._do_notify,
                args=(title, message),
                daemon=True,
            ).start()
        except Exception:
            # 极端情况：线程都无法创建时，静默失败
            pass

    def _do_notify(self, title: str, message: str) -> None:
        """实际调用 plyer 通知 API。"""
        try:
            from plyer import notification  # type: ignore[import-untyped]

            with self._lock:
                notification.notify(
                    title=title,
                    message=message,
                    app_name=self.app_name,
                    app_icon=self.icon_path or "",
                    timeout=int(_TOAST_DURATION),
                )
        except ImportError:
            logger.debug("plyer 不可用，跳过通知: %s — %s", title, message)
        except Exception:
            # plyer 通知失败不影响主流程
            logger.debug("系统通知发送失败: %s — %s", title, message, exc_info=True)
