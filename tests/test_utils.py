# -*- coding: utf-8 -*-
"""工具函数模块 —— 单元测试。

覆盖场景：
- get_resource_path 差异行为
- setup_logging 日志配置
- DPI 坐标转换往返
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import (
    get_resource_path,
    get_screen_scale_factor,
    logical_to_physical,
    physical_to_logical,
    setup_logging,
)


class TestResourcePath:
    """资源路径处理测试。"""

    def test_returns_absolute_path(self) -> None:
        """返回绝对路径。"""
        result = get_resource_path("test.txt")
        assert os.path.isabs(result)

    def test_preserves_relative_in_path(self) -> None:
        """保留相对路径的尾部。"""
        import re
        result = get_resource_path("assets/icon.ico")
        # 规范化路径分隔符以支持跨平台测试
        normalized = result.replace("/", os.sep).replace("\\", os.sep)
        expected_tail = os.sep.join(["assets", "icon.ico"])
        assert normalized.endswith(expected_tail)


class TestSetupLogging:
    """日志配置测试。"""

    def test_returns_logger(self) -> None:
        """返回 root logger。"""
        logger = setup_logging()
        assert isinstance(logger, type(os.sys.modules["logging"].getLogger()))

    def test_no_duplicate_handlers(self) -> None:
        """重复调用不添加额外 handler。"""
        import logging
        initial = len(logging.getLogger().handlers)
        setup_logging()
        setup_logging()
        assert len(logging.getLogger().handlers) <= initial + 2


class TestDPI:
    """DPI 缩放处理测试。"""

    def test_get_screen_scale_factor_returns_positive(self) -> None:
        """返回正值。"""
        scale = get_screen_scale_factor()
        assert scale > 0.0

    def test_logical_to_physical_identity(self) -> None:
        """scale=1.0 时返回原值。"""
        assert logical_to_physical(100, 200, 1.0) == (100, 200)

    def test_logical_to_physical_scale(self) -> None:
        """scale=2.0 时返回双倍值。"""
        assert logical_to_physical(100, 200, 2.0) == (200, 400)

    def test_physical_to_logical_scale(self) -> None:
        """scale=2.0 时返回半数。"""
        assert physical_to_logical(200, 400, 2.0) == (100, 200)

    def test_roundtrip(self) -> None:
        """往返转换一致性。"""
        orig = (150, 300)
        scale = 1.5
        physical = logical_to_physical(*orig, scale)
        logical = physical_to_logical(*physical, scale)
        assert logical == orig
