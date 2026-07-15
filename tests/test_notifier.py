# -*- coding: utf-8 -*-
"""系统通知模块 —— 单元测试（v2）。

覆盖场景：
- 预定义通知方法正常调用（含新增的截图取消通知）
- 通知失败时静默处理
- 通用通知方法
"""

import os
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from notifier import Notifier


@pytest.fixture
def notifier() -> Notifier:
    """创建 Notifier 实例。"""
    return Notifier(app_name="TestOCR")


class TestPredefinedNotifications:
    """预定义通知场景测试。"""

    def test_notify_success(self, notifier: Notifier) -> None:
        """成功通知应包含字符数。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_success(42)
            mock_notify.assert_called_once()
            args = mock_notify.call_args[0]
            assert "文字已复制到剪贴板" in args[0]
            assert "42" in args[1]

    def test_notify_no_text(self, notifier: Notifier) -> None:
        """识别为空通知。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_no_text()
            mock_notify.assert_called_once()
            assert "未识别到文字" == mock_notify.call_args[0][0]

    def test_notify_screenshot_cancelled(self, notifier: Notifier) -> None:
        """截图取消通知。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_screenshot_cancelled()
            mock_notify.assert_called_once()
            assert "已取消截图" == mock_notify.call_args[0][0]

    def test_notify_timeout(self, notifier: Notifier) -> None:
        """超时通知。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_timeout()
            mock_notify.assert_called_once()
            assert "超时" in mock_notify.call_args[0][0]

    def test_notify_init_failed(self, notifier: Notifier) -> None:
        """初始化失败通知。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_init_failed()
            mock_notify.assert_called_once()
            assert "OCR" in mock_notify.call_args[0][0]

    def test_notify_hotkey_conflict(self, notifier: Notifier) -> None:
        """快捷键冲突通知应包含备用快捷键。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_hotkey_conflict("<alt>+b")
            mock_notify.assert_called_once()
            assert "<alt>+b" in mock_notify.call_args[0][1]


class TestNotifyFailure:
    """通知失败处理测试。"""

    def test_notify_info_custom(self, notifier: Notifier) -> None:
        """自定义通知消息。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_info("Custom Title", "Custom Message")
            mock_notify.assert_called_once_with("Custom Title", "Custom Message")
