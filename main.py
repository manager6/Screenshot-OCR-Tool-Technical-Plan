# -*- coding: utf-8 -*-
"""截图OCR工具 v2 —— 程序入口。

内置截图模式：Alt+A → 全屏遮罩层 → 拖拽选框 → Enter 确认 / Esc 取消
→ OCR 识别 → 剪贴板 → 通知。

遵循单文件启动、全后台线程、优雅退出的设计。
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
from screenshot_overlay import ScreenshotOverlay
from tray_icon import TrayIcon
from utils import get_resource_path, setup_logging

logger: Optional[logging.Logger] = None

_exception_lock = threading.Lock()
_consecutive_errors: int = 0
_MAX_CONSECUTIVE_ERRORS: int = 3


class AppController:
    """应用程序主控制器（v2）。

    负责初始化并协调所有业务模块：
    配置、通知、OCR引擎、剪贴板、快捷键、截图遮罩层、系统托盘。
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
        self.clipboard = ClipboardHandler(
            max_image_size=(1920, 1080),
            preprocess_gray=False,
        )

        # ---- 快捷键监听 ----
        self.hotkey = HotkeyListener(
            config=self.config,
            notifier=self.notifier,
            on_trigger=self._on_screenshot_triggered,
        )

        # ---- 系统托盘 ----
        self.tray = TrayIcon(
            config=self.config,
            notifier=self.notifier,
            on_screenshot=self._on_screenshot_triggered,
            on_pause_toggle=self._on_pause_toggle,
            on_exit=self._shutdown,
        )

        # ---- 状态标志 ----
        self._shutting_down = threading.Event()
        self._screenshot_lock = threading.Lock()
        self._ocr_ready = threading.Event()

    # ------------------------------------------------------------------
    # 启动 / 关闭
    # ------------------------------------------------------------------

    def run(self) -> None:
        """启动应用程序：后台加载 OCR → 启动快捷键 → 进入托盘主循环。"""
        global logger

        threading.Thread(
            target=self._init_ocr_background,
            daemon=True,
        ).start()

        threading.Thread(
            target=self._start_hotkey_safe,
            daemon=True,
        ).start()

        self.tray.run()

    # ------------------------------------------------------------------
    # 内部：初始化
    # ------------------------------------------------------------------

    def _init_ocr_background(self) -> None:
        """后台线程：初始化 OCR 模型。"""
        try:
            logger.info("正在加载 OCR 模型（后台）...")
            self.ocr_engine.initialize()
            self._ocr_ready.set()
            logger.info("OCR 模型加载完成")
        except Exception as exc:
            logger.error("OCR 引擎初始化失败: %s", exc, exc_info=True)
            self.notifier.notify_init_failed()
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

    def _on_pause_toggle(self, paused: bool) -> None:
        """暂停/恢复快捷键切换回调。"""
        if paused:
            self.hotkey.pause()
        else:
            self.hotkey.resume()

    def _on_screenshot_triggered(self) -> None:
        """快捷键触发 / 托盘菜单触发 → 进入截图模式。

        在后台线程中执行，避免阻塞快捷键监听和托盘。
        """
        threading.Thread(
            target=self._run_screenshot_pipeline,
            daemon=True,
        ).start()

    # ------------------------------------------------------------------
    # 内部：截图 → OCR → 剪贴板流水线
    # ------------------------------------------------------------------

    def _run_screenshot_pipeline(self) -> None:
        """完整的截图 → OCR → 写入剪贴板 → 通知流程。"""
        # 防止重复触发
        if self._screenshot_lock.locked():
            logger.debug("上一次截图仍在进行中，忽略本次触发")
            return

        with self._screenshot_lock:
            try:
                self._do_screenshot_pipeline()
            except Exception as exc:
                logger.exception("截图识别流程异常: %s", exc)
                self._record_error()

    def _do_screenshot_pipeline(self) -> None:
        """截图识别流水线的核心逻辑。"""
        global _consecutive_errors

        # 1. 暂停快捷键，避免截图模式下重复触发
        self.hotkey.pause()
        self.tray.set_state_screenshot()

        try:
            # 2. 进入截图模式
            config_dict = self.config.get_all()
            overlay = ScreenshotOverlay(config_dict)
            image = overlay.run()

            if image is None:
                # 用户取消
                self.tray.set_state_normal()
                self.notifier.notify_screenshot_cancelled()
                logger.info("截图已取消")
                return

            # 3. 预处理
            image = self.clipboard.preprocess_image(image)

            # 4. OCR 识别
            self.tray.set_state_loading()
            timeout = self.config.get("recognition_timeout") or 5

            try:
                text, _confidence = self.ocr_engine.recognize(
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
                self.tray.set_state_error()
                self._save_fallback_text(text)
                self._record_error()

        finally:
            # 恢复快捷键
            self.hotkey.resume()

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
        sys.exit(0)


# ------------------------------------------------------------------
# 入口
# ------------------------------------------------------------------

def main() -> None:
    """应用程序主入口。"""
    global logger

    logger = setup_logging()

    logger.info("=" * 50)
    logger.info("截图OCR工具 v2 启动")
    logger.info("=" * 50)

    os.chdir(os.path.dirname(os.path.abspath(sys.argv[0])))

    app = AppController()
    app.run()


if __name__ == "__main__":
    main()
