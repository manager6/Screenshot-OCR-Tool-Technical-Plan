# -*- coding: utf-8 -*-
"""截图OCR工具 —— 程序入口。

初始化日志、配置、OCR 引擎、快捷键监听、系统托盘，并编排
各模块间的回调联动。遵循单文件启动、全后台线程、优雅退出的设计。
"""

import logging
import os
import sys
import threading
from typing import Optional

from clipboard_handler import ClipboardHandler
from config import ConfigManager
from hotkey_listener import HotkeyListener
from notifier import Notifier
from ocr_engine import OCREngine
from tray_icon import TrayIcon
from utils import get_resource_path, setup_logging

logger: Optional[logging.Logger] = None

# 连续异常计数器锁
_exception_lock = threading.Lock()
_consecutive_errors: int = 0
_MAX_CONSECUTIVE_ERRORS: int = 3


class AppController:
    """应用程序主控制器。

    负责初始化并协调所有业务模块：配置、通知、OCR引擎、
    剪贴板处理、快捷键监听和系统托盘。
    """

    def __init__(self) -> None:
        """初始化所有模块并编排回调。"""
        # ---- 配置 ----
        self.config = ConfigManager()

        # ---- 通知 ----
        icon_path = get_resource_path("assets/icon.ico")
        self.notifier = Notifier(app_name="截图OCR", icon_path=icon_path)

        # ---- OCR 引擎 ----
        lang = self.config.get("lang") or "ch"
        use_gpu = self.config.get("use_gpu") or False
        self.ocr_engine = OCREngine(
            config=self.config,
            lang=lang,
            use_gpu=use_gpu,
        )

        # ---- 剪贴板处理器 ----
        max_size = self.config.get("max_image_size") or [1920, 1080]
        preprocess_gray = self.config.get("preprocess_gray") or False
        self.clipboard = ClipboardHandler(
            max_image_size=tuple(max_size),
            preprocess_gray=preprocess_gray,
        )

        # ---- 快捷键监听 ----
        self.hotkey = HotkeyListener(
            config=self.config,
            notifier=self.notifier,
            on_trigger=self._on_hotkey_triggered,
        )

        # ---- 系统托盘 ----
        self.tray = TrayIcon(
            config=self.config,
            notifier=self.notifier,
            on_recognize=self._run_recognition,
            on_pause_toggle=self._on_pause_toggle,
            on_exit=self._shutdown,
        )

        # ---- 状态标志 ----
        self._shutting_down = threading.Event()
        self._recognition_lock = threading.Lock()
        self._recognition_in_progress = False

    # ------------------------------------------------------------------
    # 启动 / 关闭
    # ------------------------------------------------------------------

    def run(self) -> None:
        """启动应用程序：加载 OCR 模型 → 启动快捷键 → 进入托盘主循环。"""
        global logger

        # 1. 在后台线程初始化 OCR 模型
        threading.Thread(
            target=self._init_ocr_background,
            daemon=True,
        ).start()

        # 2. 在后台线程启动快捷键监听（pynput 需要自己的线程）
        threading.Thread(
            target=self._start_hotkey_safe,
            daemon=True,
        ).start()

        # 3. 运行系统托盘（阻塞主线程）
        self.tray.run()

    # ------------------------------------------------------------------
    # 内部：初始化
    # ------------------------------------------------------------------

    def _init_ocr_background(self) -> None:
        """后台线程：初始化 OCR 模型。"""
        try:
            logger.info("正在加载 OCR 模型（后台）...")
            self.ocr_engine.initialize()
            logger.info("OCR 模型加载完成")
        except Exception as exc:
            logger.error("OCR 引擎初始化失败: %s", exc, exc_info=True)
            self.notifier.notify_init_failed()
            # 初始化失败后优雅退出
            self._shutdown()

    def _start_hotkey_safe(self) -> None:
        """安全启动快捷键监听。"""
        try:
            self.hotkey.start()
        except Exception as exc:
            logger.error("快捷键监听启动失败: %s", exc, exc_info=True)

    # ------------------------------------------------------------------
    # 内部：回调
    # ------------------------------------------------------------------

    def _on_hotkey_triggered(self) -> None:
        """快捷键触发回调 —— 派发给工作线程。"""
        threading.Thread(
            target=self._run_recognition,
            daemon=True,
        ).start()

    def _on_pause_toggle(self, paused: bool) -> None:
        """暂停/恢复快捷键切换回调。"""
        if paused:
            self.hotkey.pause()
        else:
            self.hotkey.resume()

    # ------------------------------------------------------------------
    # 内部：核心识别流程
    # ------------------------------------------------------------------

    def _run_recognition(self) -> None:
        """执行完整的"读剪贴板 → OCR → 写回剪贴板 → 通知"流程。

        此方法在独立的后台线程中执行，确保不阻塞快捷键监听和托盘。
        """
        # 防止重复触发
        if self._recognition_lock.locked():
            logger.debug("上一次识别仍在进行中，忽略本次触发")
            return

        with self._recognition_lock:
            try:
                self._do_recognition()
            except Exception as exc:
                logger.exception("识别流程异常: %s", exc)
                self._record_error()

    def _do_recognition(self) -> None:
        """识别流程的核心逻辑。"""
        global _consecutive_errors

        self.tray.set_state_loading()

        # 1. 判断剪贴板内容类型
        content_type = self.clipboard.get_content_type()

        if content_type == "text":
            self.tray.set_state_normal()
            self.notifier.notify_already_text()
            return

        if content_type == "empty":
            self.tray.set_state_normal()
            self.notifier.notify_no_image()
            return

        # 2. 读取图片
        image = self.clipboard.get_image()
        if image is None:
            self.tray.set_state_normal()
            self.notifier.notify_no_image()
            return

        # 3. 预处理
        image = self.clipboard.preprocess_image(image)

        # 4. OCR 识别
        timeout = self.config.get("recognition_timeout") or 5
        try:
            text, confidence = self.ocr_engine.recognize(
                image,
                timeout=float(timeout),
            )
        except TimeoutError:
            self.tray.set_state_normal()
            self.notifier.notify_timeout()
            self._record_error()
            return
        except RuntimeError as exc:
            self.tray.set_state_error()
            self.notifier.notify_init_failed()
            logger.error("OCR 引擎异常: %s", exc)
            self._record_error()
            return

        # 5. 判断结果
        if not text or not text.strip():
            self.tray.set_state_normal()
            self.notifier.notify_no_text()
            with _exception_lock:
                _consecutive_errors = 0
            return

        # 6. 写入剪贴板
        success = self.clipboard.copy_text(text)

        if success:
            char_count = len(text)
            self.tray.set_state_normal()
            self.notifier.notify_success(char_count)
            logger.info("识别成功：%d 字符已写入剪贴板", char_count)
            with _exception_lock:
                _consecutive_errors = 0
        else:
            # 写入失败，写入临时文件作为备选
            self.tray.set_state_error()
            self._save_fallback_text(text)
            self._record_error()

    # ------------------------------------------------------------------
    # 内部：异常恢复
    # ------------------------------------------------------------------

    def _record_error(self) -> None:
        """记录异常并检查是否需要提示重启。"""
        global _consecutive_errors
        with _exception_lock:
            _consecutive_errors += 1
            if _consecutive_errors >= _MAX_CONSECUTIVE_ERRORS:
                self.notifier.notify_info(
                    "截图OCR",
                    "连续异常，请考虑重启程序",
                )
                _consecutive_errors = 0

    def _save_fallback_text(self, text: str) -> None:
        """将识别结果保存到临时文件，提示用户手动复制。"""
        try:
            fallback_path = get_resource_path("logs/ocr_fallback.txt")
            os.makedirs(os.path.dirname(fallback_path), exist_ok=True)
            with open(fallback_path, "w", encoding="utf-8") as f:
                f.write(text)
            self.notifier.notify_info(
                "截图OCR",
                f"剪贴板写入失败，结果已保存至:\n{fallback_path}",
            )
        except Exception as exc:
            logger.error("无法写入备用文本文件: %s", exc)
            self.notifier.notify_info("截图OCR", "剪贴板写入失败，请重试")

    # ------------------------------------------------------------------
    # 内部：关闭
    # ------------------------------------------------------------------

    def _shutdown(self) -> None:
        """优雅关闭程序。"""
        if self._shutting_down.is_set():
            return
        self._shutting_down.set()

        logger.info("正在关闭程序...")
        self.hotkey.stop()
        self.tray.stop()
        # 强制退出以清理所有子线程
        sys.exit(0)


# ------------------------------------------------------------------
# 入口
# ------------------------------------------------------------------

def main() -> None:
    """应用程序主入口。"""
    global logger

    # 日志初始化
    logger = setup_logging()

    logger.info("=" * 50)
    logger.info("截图OCR工具 启动")
    logger.info("=" * 50)

    # 确保当前工作目录为 exe/脚本所在目录
    os.chdir(os.path.dirname(os.path.abspath(sys.argv[0])))

    # 创建并运行主控制器
    app = AppController()
    app.run()


if __name__ == "__main__":
    main()
