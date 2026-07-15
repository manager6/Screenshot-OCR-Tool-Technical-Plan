# -*- coding: utf-8 -*-
"""全局快捷键监听模块。

基于 pynput 实现全局快捷键注册与热键触发回调。支持暂停/恢复、
快捷键冲突时的备用快捷键切换，以及线程安全的状态管理。
"""

import logging
import threading
from typing import Callable, Optional

from config import ConfigManager
from notifier import Notifier

logger = logging.getLogger(__name__)

# 备用快捷键列表（当前快捷键冲突时依次尝试）
_FALLBACK_HOTKEYS = [
    "<alt>+b",
    "<alt>+x",
    "<ctrl>+alt+v",
    "<ctrl>+alt+b",
]


class HotkeyListener:
    """全局快捷键监听器。

    使用 pynput.keyboard.GlobalHotKeys 注册全局热键。
    通过内部事件标志控制暂停/恢复，所有回调在主线程之外的安全线程中执行。

    Attributes:
        config: ConfigManager 实例，读写 hotkey 配置。
        notifier: Notifier 实例，用于冲突提醒。
        on_trigger: 快捷键触发时的回调函数。
        _paused: 是否已暂停快捷键监听。
    """

    def __init__(
        self,
        config: ConfigManager,
        notifier: Notifier,
        on_trigger: Callable[[], None],
    ) -> None:
        """初始化快捷键监听器。

        Args:
            config: 配置管理器。
            notifier: 系统通知器。
            on_trigger: 热键触发时的回调（在主线程调用，应快速返回）。
        """
        self.config: ConfigManager = config
        self.notifier: Notifier = notifier
        self.on_trigger: Callable[[], None] = on_trigger
        self._paused: threading.Event = threading.Event()
        self._listener: Optional[object] = None
        self._running: bool = False
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # 公开 API
    # ------------------------------------------------------------------

    def start(self) -> None:
        """启动快捷键监听（阻塞当前线程）。

        注册由 config.json 中 hotkey 字段指定的快捷键组合。
        若注册失败尝试备用快捷键。此方法会阻塞直到 stop() 被调用。
        """
        hotkey: str = self.config.get("hotkey") or "<alt>+v"
        registered = self._try_register(hotkey)

        if not registered:
            # 尝试备用快捷键
            for fallback in _FALLBACK_HOTKEYS:
                logger.warning("快捷键 %s 注册失败，尝试备用: %s", hotkey, fallback)
                registered = self._try_register(fallback)
                if registered:
                    self.config.set("hotkey", fallback)
                    self.notifier.notify_hotkey_conflict(fallback)
                    hotkey = fallback
                    break

        if not registered:
            logger.error("所有快捷键均注册失败")
            self.notifier.notify_info(
                "截图OCR",
                "快捷键注册失败，请检查是否有其他程序占用",
            )
            return

        self._running = True
        logger.info("快捷键监听已启动: %s", hotkey)

        try:
            with self._listener as listener:
                if listener is not None:
                    listener.join()
        except Exception as exc:
            logger.error("快捷键监听异常: %s", exc, exc_info=True)
            self.notifier.notify_info("截图OCR", "快捷键监听异常，请重启程序")

    def stop(self) -> None:
        """停止快捷键监听。"""
        self._running = False
        try:
            if self._listener is not None:
                self._listener.Stop()
        except Exception:
            pass
        logger.info("快捷键监听已停止")

    def pause(self) -> None:
        """暂停快捷键响应（热键注册不释放，但触发回调不执行）。"""
        self._paused.set()
        logger.info("快捷键已暂停")

    def resume(self) -> None:
        """恢复快捷键响应。"""
        self._paused.clear()
        logger.info("快捷键已恢复")

    @property
    def is_paused(self) -> bool:
        """返回当前快捷键是否处于暂停状态。"""
        return self._paused.is_set()

    @property
    def is_running(self) -> bool:
        """返回监听器是否在运行。"""
        return self._running

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------

    def _try_register(self, hotkey: str) -> bool:
        """尝试注册指定的快捷键组合。

        Args:
            hotkey: pynput 格式的快捷键字符串（如 "<alt>+v"）。

        Returns:
            True 表示注册成功。
        """
        try:
            from pynput import keyboard  # type: ignore[import-untyped]
        except ImportError:
            logger.error("pynput 未安装")
            return False

        try:
            self._listener = keyboard.GlobalHotKeys({hotkey: self._on_hotkey})
            # 不在此处 start() —— 由 start() 方法通过 with 语句统一管理
            return True
        except Exception as exc:
            logger.error("注册快捷键 %s 失败: %s", hotkey, exc)
            return False

    def _on_hotkey(self) -> None:
        """热键触发时的内部回调。

        在 pynput 的监听线程中调用，因此需要检查暂停状态后
        将回调委托给外部 on_trigger（外部应再派发给工作线程）。
        """
        if self._paused.is_set():
            logger.debug("快捷键已暂停，忽略触发")
            return

        logger.debug("快捷键触发")
        try:
            self.on_trigger()
        except Exception as exc:
            logger.error("快捷键回调异常: %s", exc, exc_info=True)
