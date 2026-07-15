# -*- coding: utf-8 -*-
"""剪贴板处理模块 —— 单元测试。

覆盖场景：
- 读取图片 / 文本 / 空剪贴板
- 图片预处理（缩放、灰度）
- 剪贴板写入重试
- 内容类型判断
"""

import os
import sys
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

# 确保项目根目录在 sys.path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import clipboard_handler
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


class TestGetImage:
    """剪贴板图片读取测试。"""

    def test_get_image_no_image(self, handler: ClipboardHandler) -> None:
        """剪贴板不含图片时应返回 None。"""
        with patch.object(clipboard_handler.ImageGrab, "grabclipboard", return_value=None):
            result = handler.get_image()
            assert result is None

    def test_get_image_returns_rgb(
        self, handler: ClipboardHandler, sample_image: Image.Image
    ) -> None:
        """获取的图片应转换为 RGB 模式。"""
        rgba_image = sample_image.convert("RGBA")
        with patch.object(
            clipboard_handler.ImageGrab, "grabclipboard", return_value=rgba_image
        ):
            result = handler.get_image()
            assert result is not None
            assert result.mode == "RGB"

    def test_get_image_already_rgb(
        self, handler: ClipboardHandler, sample_image: Image.Image
    ) -> None:
        """已为 RGB 模式的图片原样返回。"""
        with patch.object(
            clipboard_handler.ImageGrab, "grabclipboard", return_value=sample_image
        ):
            result = handler.get_image()
            assert result is not None
            assert result.mode == "RGB"

    def test_get_image_exception(self, handler: ClipboardHandler) -> None:
        """读取异常时应返回 None。"""
        with patch.object(
            clipboard_handler.ImageGrab,
            "grabclipboard",
            side_effect=OSError("clipboard error"),
        ):
            result = handler.get_image()
            assert result is None


class TestGetText:
    """剪贴板文本读取测试。"""

    def test_get_text_with_content(self, handler: ClipboardHandler) -> None:
        """剪贴板有文本时应返回字符串。"""
        # pyperclip 在 get_text() 内部被 import，patch sys.modules
        mock_pyperclip = MagicMock()
        mock_pyperclip.paste.return_value = "Hello World"
        with patch.dict("sys.modules", pyperclip=mock_pyperclip):
            result = handler.get_text()
            assert result == "Hello World"

    def test_get_text_empty_string(self, handler: ClipboardHandler) -> None:
        """剪贴板文本为空字符串时应返回 None。"""
        mock_pyperclip = MagicMock()
        mock_pyperclip.paste.return_value = ""
        with patch.dict("sys.modules", pyperclip=mock_pyperclip):
            result = handler.get_text()
            assert result is None

    def test_get_text_whitespace_only(self, handler: ClipboardHandler) -> None:
        """纯空白字符应返回 None。"""
        mock_pyperclip = MagicMock()
        mock_pyperclip.paste.return_value = "   \n  "
        with patch.dict("sys.modules", pyperclip=mock_pyperclip):
            result = handler.get_text()
            assert result is None

    def test_get_text_exception(self, handler: ClipboardHandler) -> None:
        """读取异常时应返回 None。"""
        mock_pyperclip = MagicMock()
        mock_pyperclip.paste.side_effect = RuntimeError("pyperclip error")
        with patch.dict("sys.modules", pyperclip=mock_pyperclip):
            result = handler.get_text()
            assert result is None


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
        # 宽高比应保持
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
        # 灰度化后再转回 RGB，所有像素的 R=G=B
        pixels = list(result.getdata())
        for r, g, b in pixels[:10]:  # 抽样检查
            assert r == g == b


class TestGetContentType:
    """剪贴板内容类型判断测试。"""

    def test_content_type_image(self, handler: ClipboardHandler) -> None:
        """含图片的剪贴板应返回 'image'。"""
        with patch.object(handler, "get_image", return_value=Image.new("RGB", (1, 1))):
            assert handler.get_content_type() == "image"

    def test_content_type_text(self, handler: ClipboardHandler) -> None:
        """含文本的剪贴板应返回 'text'。"""
        with patch.object(handler, "get_image", return_value=None):
            with patch.object(handler, "get_text", return_value="hello"):
                assert handler.get_content_type() == "text"

    def test_content_type_empty(self, handler: ClipboardHandler) -> None:
        """空剪贴板应返回 'empty'。"""
        with patch.object(handler, "get_image", return_value=None):
            with patch.object(handler, "get_text", return_value=None):
                assert handler.get_content_type() == "empty"
