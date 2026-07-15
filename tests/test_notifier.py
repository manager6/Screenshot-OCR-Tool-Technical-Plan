# -*- coding: utf-8 -*-
"""系统通知模块 —— 单元测试。

覆盖场景：
- 预定义通知方法正常调用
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
            args = mock_notify.call_args[0]
            assert "未识别到文字" == args[0]

    def test_notify_no_image(self, notifier: Notifier) -> None:
        """无图片通知。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_no_image()
            mock_notify.assert_called_once()
            args = mock_notify.call_args[0]
            assert "请先截图" == args[0]

    def test_notify_already_text(self, notifier: Notifier) -> None:
        """已是文字通知。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_already_text()
            mock_notify.assert_called_once()
            args = mock_notify.call_args[0]
            assert "已是文字" in args[0]

    def test_notify_timeout(self, notifier: Notifier) -> None:
        """超时通知。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_timeout()
            mock_notify.assert_called_once()
            args = mock_notify.call_args[0]
            assert "超时" in args[0]

    def test_notify_init_failed(self, notifier: Notifier) -> None:
        """初始化失败通知。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_init_failed()
            mock_notify.assert_called_once()
            args = mock_notify.call_args[0]
            assert "OCR" in args[0]

    def test_notify_hotkey_conflict(self, notifier: Notifier) -> None:
        """快捷键冲突通知应包含备用快捷键。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_hotkey_conflict("<alt>+b")
            mock_notify.assert_called_once()
            args = mock_notify.call_args[0]
            assert "<alt>+b" in args[1]


class TestNotifyFailure:
    """通知失败处理测试。"""

    def test_plyer_import_error_handled(self, notifier: Notifier) -> None:
        """plyer 不可用时不应抛出异常。"""
        # plyer 是在 _do_notify 内部惰性导入的，mock sys.modules
        with patch.dict("sys.modules", plyer=None):
            # 不应抛出异常
            notifier.notify_success(10)
            # 给 daemon 线程一点时间
            import time
            time.sleep(0.2)

    def test_plyer_runtime_error_handled(self, notifier: Notifier) -> None:
        """通知发送失败时不应抛出异常。"""
        mock_plyer = MagicMock()
        mock_plyer.notification.notify.side_effect = RuntimeError("notification failed")
        with patch.dict("sys.modules", plyer=mock_plyer):
            notifier.notify_no_image()
            import time
            time.sleep(0.2)

    def test_notify_info_custom(self, notifier: Notifier) -> None:
        """自定义通知消息。"""
        with patch.object(notifier, "_notify") as mock_notify:
            notifier.notify_info("Custom Title", "Custom Message")
            mock_notify.assert_called_once_with("Custom Title", "Custom Message")
