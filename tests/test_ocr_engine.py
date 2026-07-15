# -*- coding: utf-8 -*-
"""OCR 引擎模块 —— 单元测试。

覆盖场景：
- 正常识别（模拟 EasyOCR 返回值）
- 空识别结果
- 置信度过滤
- 初始化失败
- 超时处理
"""

import os
import sys
import time
from unittest.mock import MagicMock, Mock, patch

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ocr_engine
from ocr_engine import OCREngine


@pytest.fixture
def mock_config() -> Mock:
    """创建模拟的 ConfigManager。"""
    config = Mock()
    config.get.return_value = 0.5  # confidence_threshold
    return config


@pytest.fixture
def sample_image() -> Image.Image:
    """创建测试图片。"""
    return Image.new("RGB", (200, 100), color=(255, 255, 255))


@pytest.fixture
def engine(mock_config: Mock) -> OCREngine:
    """创建已初始化（模拟）的 OCR 引擎。"""
    engine = OCREngine(config=mock_config, lang="ch", use_gpu=False)
    engine._initialized = True
    engine._ocr = Mock()
    return engine


class TestInitialization:
    """模型初始化测试。"""

    def test_lazy_init_not_called_on_create(self, mock_config: Mock) -> None:
        """创建引擎时不应立即初始化。"""
        engine = OCREngine(config=mock_config)
        assert engine._initialized is False
        assert engine._ocr is None

    def test_explicit_initialize(self, mock_config: Mock) -> None:
        """显式调用 initialize 应加载模型。"""
        mock_easyocr = MagicMock()
        with patch.dict("sys.modules", easyocr=mock_easyocr):
            engine = OCREngine(config=mock_config)
            engine.initialize()
            assert engine._initialized is True
            mock_easyocr.Reader.assert_called_once()
            # 验证 lang 映射："ch" -> ["ch_sim", "en"]
            call_kwargs = mock_easyocr.Reader.call_args[1]
            assert call_kwargs["lang_list"] == ["ch_sim", "en"]

    def test_double_initialize_only_once(self, mock_config: Mock) -> None:
        """重复调用 initialize 只初始化一次。"""
        mock_easyocr = MagicMock()
        with patch.dict("sys.modules", easyocr=mock_easyocr):
            engine = OCREngine(config=mock_config)
            engine.initialize()
            engine.initialize()
            mock_easyocr.Reader.assert_called_once()

    def test_init_failure_raises(self, mock_config: Mock) -> None:
        """初始化失败应抛出 RuntimeError。"""
        mock_easyocr = MagicMock()
        mock_easyocr.Reader.side_effect = ImportError("no easyocr")
        with patch.dict("sys.modules", easyocr=mock_easyocr):
            engine = OCREngine(config=mock_config)
            with pytest.raises(RuntimeError, match="初始化失败"):
                engine.initialize()

    def test_lang_map_en(self, mock_config: Mock) -> None:
        """lang=en 时只加载英文。"""
        mock_easyocr = MagicMock()
        with patch.dict("sys.modules", easyocr=mock_easyocr):
            engine = OCREngine(config=mock_config, lang="en")
            engine.initialize()
            call_kwargs = mock_easyocr.Reader.call_args[1]
            assert call_kwargs["lang_list"] == ["en"]


class TestRecognize:
    """文字识别测试。"""

    def test_recognize_normal(
        self, engine: OCREngine, sample_image: Image.Image
    ) -> None:
        """正常识别应返回文本和置信度。"""
        # EasyOCR 返回格式：List[(bbox, text, confidence)]
        engine._ocr.readtext.return_value = [
            ([[0, 0], [100, 0], [100, 20], [0, 20]], "Hello World", 0.95),
        ]

        text, confidence = engine.recognize(sample_image, timeout=5)

        assert "Hello World" in text
        assert isinstance(confidence, float)

    def test_recognize_with_multiple_lines(
        self, engine: OCREngine, sample_image: Image.Image
    ) -> None:
        """多行文字应按从上到下顺序拼接。"""
        engine._ocr.readtext.return_value = [
            ([[0, 50], [100, 50], [100, 70], [0, 70]], "第二行", 0.90),
            ([[0, 10], [100, 10], [100, 30], [0, 30]], "第一行", 0.95),
        ]

        text, _ = engine.recognize(sample_image, timeout=5)

        assert text.index("第一行") < text.index("第二行")

    def test_recognize_filter_low_confidence(
        self, engine: OCREngine, sample_image: Image.Image
    ) -> None:
        """低置信度结果应被过滤。"""
        engine._ocr.readtext.return_value = [
            ([[0, 0], [100, 0], [100, 20], [0, 20]], "高置信度", 0.95),
            ([[0, 50], [100, 50], [100, 70], [0, 70]], "低置信度", 0.30),
        ]

        text, _ = engine.recognize(sample_image, timeout=5)

        assert "高置信度" in text
        assert "低置信度" not in text

    def test_recognize_empty_result(
        self, engine: OCREngine, sample_image: Image.Image
    ) -> None:
        """无识别结果时返回空字符串。"""
        engine._ocr.readtext.return_value = []

        text, confidence = engine.recognize(sample_image, timeout=5)

        assert text == ""
        assert confidence == 0.0

    def test_recognize_none_result(
        self, engine: OCREngine, sample_image: Image.Image
    ) -> None:
        """返回 None 时返回空字符串。"""
        engine._ocr.readtext.return_value = None

        text, confidence = engine.recognize(sample_image, timeout=5)

        assert text == ""
        assert confidence == 0.0

    def test_recognize_timeout(
        self, engine: OCREngine, sample_image: Image.Image
    ) -> None:
        """识别超时应抛出 TimeoutError。"""
        def slow_ocr(*args: object, **kwargs: object) -> None:
            time.sleep(10)

        engine._ocr.readtext.side_effect = slow_ocr

        with pytest.raises(TimeoutError):
            engine.recognize(sample_image, timeout=0.1)

    def test_recognize_auto_init(
        self, mock_config: Mock, sample_image: Image.Image
    ) -> None:
        """未初始化时自动触发初始化。"""
        mock_easyocr = MagicMock()
        mock_reader = MagicMock()
        mock_reader.readtext.return_value = [
            ([[0, 0], [100, 0], [100, 20], [0, 20]], "Test", 0.90),
        ]
        mock_easyocr.Reader.return_value = mock_reader

        with patch.dict("sys.modules", easyocr=mock_easyocr):
            engine = OCREngine(config=mock_config)
            text, _ = engine.recognize(sample_image, timeout=5)

            assert engine._initialized is True
            assert "Test" in text

    def test_recognize_whitespace_cleaning(
        self, engine: OCREngine, sample_image: Image.Image
    ) -> None:
        """识别结果应去除首尾空白行。"""
        engine._ocr.readtext.return_value = [
            ([[0, 0], [100, 0], [100, 20], [0, 20]], "  ", 0.60),
            ([[0, 30], [100, 30], [100, 50], [0, 50]], "实际文字", 0.95),
            ([[0, 60], [100, 60], [100, 80], [0, 80]], "  ", 0.60),
        ]

        text, _ = engine.recognize(sample_image, timeout=5)

        assert "实际文字" in text
        assert not text.startswith("\n")
        assert not text.endswith("\n")
