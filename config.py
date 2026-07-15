# -*- coding: utf-8 -*-
"""配置管理模块。

负责读取、写入、验证和回退 config.json 配置文件。首次启动时若配置文件
不存在，自动生成包含合理默认值的配置文件。
"""

import json
import logging
import os
from threading import Lock
from typing import Any, Optional

from utils import get_resource_path

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 默认配置（与 FR-023 表格保持一致）
# ---------------------------------------------------------------------------
DEFAULT_CONFIG: dict[str, Any] = {
    "screenshot_hotkey": "<alt>+a",
    "lang": "ch",
    "use_gpu": False,
    "confidence_threshold": 0.5,
    "recognition_timeout": 5,
    "auto_start": False,
    "magnifier_size": 120,
    "magnifier_scale": 2,
    "selection_border_color": "#0096FF",
    "mask_alpha": 0.3,
}

# 配置项校验规则（key → 期望类型）
_CONFIG_SCHEMA: dict[str, Any] = {
    "screenshot_hotkey": str,
    "lang": str,
    "use_gpu": bool,
    "confidence_threshold": (int, float),
    "recognition_timeout": (int, float),
    "auto_start": bool,
    "magnifier_size": int,
    "magnifier_scale": (int, float),
    "selection_border_color": str,
    "mask_alpha": (int, float),
}


class ConfigManager:
    """JSON 配置文件管理器。

    负责配置的加载、保存、读取、写入和校验。所有对配置文件的写操作
    都是线程安全的。

    Attributes:
        config_path: 配置文件（config.json）的绝对路径。
    """

    def __init__(self, config_path: Optional[str] = None) -> None:
        """初始化配置管理器。

        Args:
            config_path: 配置文件路径，默认为程序同目录下的 config.json。
        """
        if config_path is None:
            config_path = get_resource_path("config.json")
        self.config_path: str = config_path
        self._data: dict[str, Any] = {}
        self._lock = Lock()
        self._load()

    # ------------------------------------------------------------------
    # 公开 API
    # ------------------------------------------------------------------

    def get(self, key: str) -> Any:
        """读取单个配置项。

        Args:
            key: 配置项名称。

        Returns:
            配置值；若 key 不存在返回 None。
        """
        with self._lock:
            return self._data.get(key)

    def set(self, key: str, value: Any) -> None:
        """写入单个配置项并立即持久化。

        Args:
            key: 配置项名称。
            value: 配置值。

        Raises:
            ValueError: 值类型不符合预期时抛出。
        """
        self._validate_key_type(key, value)
        with self._lock:
            self._data[key] = value
            self._save()

    def get_all(self) -> dict[str, Any]:
        """返回全部配置的浅拷贝。"""
        with self._lock:
            return dict(self._data)

    def reset_to_defaults(self) -> None:
        """将所有配置项重置为默认值并写入文件。"""
        with self._lock:
            self._data = dict(DEFAULT_CONFIG)
            self._save()
        logger.info("配置已重置为默认值")

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    def _load(self) -> None:
        """从磁盘加载配置文件。

        若文件不存在，自动生成包含默认值的配置文件。
        若文件损坏或格式错误，回退为默认配置并覆盖写入。
        """
        if not os.path.exists(self.config_path):
            self._data = dict(DEFAULT_CONFIG)
            self._save()
            logger.info("首次启动：已生成默认配置文件 %s", self.config_path)
            return

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                loaded: dict[str, Any] = json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            logger.error("配置文件损坏，将重置为默认值: %s", exc)
            self._data = dict(DEFAULT_CONFIG)
            self._save()
            return

        # 合并加载值与默认值（补齐缺失项）
        self._data = dict(DEFAULT_CONFIG)
        for key in DEFAULT_CONFIG:
            if key in loaded:
                try:
                    self._validate_key_type(key, loaded[key])
                    self._data[key] = loaded[key]
                except ValueError as exc:
                    logger.warning("%s，对该项使用默认值", exc)

    def _save(self) -> None:
        """将当前配置写入磁盘。"""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=4)
        except OSError as exc:
            logger.error("无法写入配置文件 %s: %s", self.config_path, exc)

    @staticmethod
    def _validate_key_type(key: str, value: Any) -> None:
        """校验配置项的值类型。

        Args:
            key: 配置项名称。
            value: 待校验的值。

        Raises:
            ValueError: 类型不匹配时抛出。
        """
        expected = _CONFIG_SCHEMA.get(key)
        if expected is None:
            return

        types: tuple[type, ...] = (
            expected if isinstance(expected, tuple) else (expected,)
        )
        if not isinstance(value, types):
            msg = f"配置项 '{key}' 类型错误（期望 {expected}，实际 {type(value)}）"
            raise ValueError(msg)
