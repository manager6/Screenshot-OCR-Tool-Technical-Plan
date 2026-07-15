# -*- coding: utf-8 -*-
"""剪贴板处理模块 —— 单元测试（v2）。

覆盖场景：
- 剪贴板文本写入成功 / 重试 / 全部失败
- 图片预处理（缩放、灰度）
"""

import os
import sys
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from clipboard_handler import ClipboardHandler


@pytest.fixture
def handler() -> ClipboardHandler:
    """创建默认配置的剪贴板处理器。"""
    return ClipboardHandler(
        max_image_size=(1920, 1080),
        preprocess_gray=False,
        retry_count=3,
        retry_interval=0.1,
    )


@pytest.fixture
def sample_image() -> Image.Image:
    """创建一个 400x300 的简单 RGB 测试图片。"""
    return Image.new("RGB", (400, 300), color=(255, 255, 255))


class TestCopyText:
    """剪贴板文本写入测试。"""

    def test_copy_text_success_first_try(self, handler: ClipboardHandler) -> None:
        """首次尝试即成功应返回 True。"""
        mock_pyperclip = MagicMock()
        with patch.dict("sys.modules", pyperclip=mock_pyperclip):
            result = handler.copy_text("test")
            assert result is True
            mock_pyperclip.copy.assert_called_once_with("test")

    def test_copy_text_retry_then_success(self, handler: ClipboardHandler) -> None:
        """重试后成功应返回 True。"""
        call_count = [0]
        mock_pyperclip = MagicMock()

        def flaky_copy(text: str) -> None:
            call_count[0] += 1
            if call_count[0] < 3:
                raise OSError("clipboard locked")

        mock_pyperclip.copy.side_effect = flaky_copy
        with patch.dict("sys.modules", pyperclip=mock_pyperclip):
            result = handler.copy_text("test")
            assert result is True
            assert call_count[0] == 3

    def test_copy_text_all_retries_fail(self, handler: ClipboardHandler) -> None:
        """全部重试失败应返回 False。"""
        mock_pyperclip = MagicMock()
        mock_pyperclip.copy.side_effect = OSError("clipboard locked")
        with patch.dict("sys.modules", pyperclip=mock_pyperclip):
            result = handler.copy_text("test")
            assert result is False


class TestPreprocessImage:
    """图片预处理测试。"""

    def test_no_resize_when_within_limits(
        self, handler: ClipboardHandler, sample_image: Image.Image
    ) -> None:
        """图片尺寸未超过限制时应保留原尺寸。"""
        result = handler.preprocess_image(sample_image)
        assert result.size == (400, 300)

    def test_resize_when_exceeds_limits(self, handler: ClipboardHandler) -> None:
        """图片尺寸超出限制时应等比缩放。"""
        large_image = Image.new("RGB", (3840, 2160), color=(255, 255, 255))
        result = handler.preprocess_image(large_image)
        max_w, max_h = handler.max_image_size
        assert result.size[0] <= max_w
        assert result.size[1] <= max_h
        original_ratio = 3840 / 2160
        new_ratio = result.size[0] / result.size[1]
        assert abs(original_ratio - new_ratio) < 0.01

    def test_grayscale_enabled(self, sample_image: Image.Image) -> None:
        """启用灰度预处理时应正常转换。"""
        handler = ClipboardHandler(
            max_image_size=(1920, 1080),
            preprocess_gray=True,
        )
        result = handler.preprocess_image(sample_image)
        pixels = list(result.getdata())
        for r, g, b in pixels[:10]:
            assert r == g == b
