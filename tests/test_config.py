# -*- coding: utf-8 -*-
"""配置管理模块 —— 单元测试（v2 配置项）。

覆盖场景：
- 读取默认配置（v2 新增项）
- 配置项缺失时的补齐
- 配置格式错误时的回退
- 配置项的读取/写入/重置
- 类型校验
"""

import json
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DEFAULT_CONFIG, ConfigManager


@pytest.fixture
def temp_config_file() -> str:
    """创建一个临时配置文件路径。"""
    fd, path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    yield path
    if os.path.exists(path):
        os.unlink(path)


class TestConfigDefaultCreation:
    """首次启动 / 缺省配置测试。"""

    def test_auto_create_with_defaults(self, temp_config_file: str) -> None:
        """配置文件不存在时自动创建并使用默认值。"""
        if os.path.exists(temp_config_file):
            os.unlink(temp_config_file)

        cm = ConfigManager(temp_config_file)
        data = cm.get_all()

        for key in DEFAULT_CONFIG:
            assert key in data, f"缺少配置项: {key}"
            assert data[key] == DEFAULT_CONFIG[key], f"{key} 值不匹配"

        assert os.path.exists(temp_config_file)

    def test_corrupted_config_resets(self, temp_config_file: str) -> None:
        """配置文件损坏时应重置为默认值。"""
        with open(temp_config_file, "w") as f:
            f.write("this is not valid json {{")

        cm = ConfigManager(temp_config_file)
        data = cm.get_all()

        for key in DEFAULT_CONFIG:
            assert key in data
            assert data[key] == DEFAULT_CONFIG[key]

    def test_missing_keys_filled(self, temp_config_file: str) -> None:
        """配置文件中缺少的项应使用默认值填充。"""
        partial_config = {"screenshot_hotkey": "<ctrl>+x"}
        with open(temp_config_file, "w", encoding="utf-8") as f:
            json.dump(partial_config, f)

        cm = ConfigManager(temp_config_file)
        data = cm.get_all()

        assert data["screenshot_hotkey"] == "<ctrl>+x"
        assert data["lang"] == DEFAULT_CONFIG["lang"]
        assert data["mask_alpha"] == DEFAULT_CONFIG["mask_alpha"]


class TestConfigReadWrite:
    """配置读写测试。"""

    def test_get_existing_key(self, temp_config_file: str) -> None:
        """读取已存在的配置项。"""
        cm = ConfigManager(temp_config_file)
        assert cm.get("screenshot_hotkey") == "<alt>+a"
        assert cm.get("magnifier_size") == 120

    def test_set_and_persist(self, temp_config_file: str) -> None:
        """设置配置项后应持久化到文件。"""
        cm = ConfigManager(temp_config_file)
        cm.set("screenshot_hotkey", "<ctrl>+shift+a")

        cm2 = ConfigManager(temp_config_file)
        assert cm2.get("screenshot_hotkey") == "<ctrl>+shift+a"

    def test_reset_to_defaults(self, temp_config_file: str) -> None:
        """重置后全部恢复默认值。"""
        cm = ConfigManager(temp_config_file)
        cm.set("screenshot_hotkey", "<alt>+x")
        cm.set("lang", "en")

        cm.reset_to_defaults()

        data = cm.get_all()
        assert data["screenshot_hotkey"] == DEFAULT_CONFIG["screenshot_hotkey"]
        assert data["lang"] == DEFAULT_CONFIG["lang"]

    def test_type_validation_rejects_wrong_type(self, temp_config_file: str) -> None:
        """设置错误类型的值应抛出 ValueError。"""
        cm = ConfigManager(temp_config_file)
        with pytest.raises(ValueError):
            cm.set("use_gpu", "not_a_bool")

    def test_v2_new_keys_exist(self, temp_config_file: str) -> None:
        """验证 v2 新增配置项存在。"""
        cm = ConfigManager(temp_config_file)
        assert cm.get("screenshot_hotkey") == "<alt>+a"
        assert cm.get("magnifier_size") == 120
        assert cm.get("magnifier_scale") == 2
        assert cm.get("selection_border_color") == "#0096FF"
        assert cm.get("mask_alpha") == 0.3


class TestConfigTypeValidation:
    """配置类型校验测试。"""

    def test_invalid_type_in_file_uses_default(self, temp_config_file: str) -> None:
        """文件中某配置项类型错误时，该项使用默认值。"""
        with open(temp_config_file, "w", encoding="utf-8") as f:
            json.dump({"confidence_threshold": "not_a_number"}, f)

        cm = ConfigManager(temp_config_file)
        assert (
            cm.get("confidence_threshold")
            == DEFAULT_CONFIG["confidence_threshold"]
        )
