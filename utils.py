# -*- coding: utf-8 -*-
"""工具函数模块 —— 资源路径处理与日志配置。

提供 PyInstaller 打包环境下的资源文件路径解析，以及统一的
日志配置（按日期轮转，单文件 ≤10MB，保留 3 个备份）。
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from typing import Optional


def get_resource_path(relative_path: str) -> str:
    """获取资源文件的绝对路径，兼容开发环境和 PyInstaller 打包环境。

    Args:
        relative_path: 相对于项目根目录的资源路径。

    Returns:
        资源文件的绝对路径。
    """
    if hasattr(sys, "_MEIPASS"):
        base_path: str = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def setup_logging(
    log_dir: Optional[str] = None,
    level: int = logging.INFO,
) -> logging.Logger:
    """配置全局日志系统。

    日志同时输出到控制台和按日期轮转的文件。文件写入程序同目录下的
    logs/ 文件夹，单文件上限 10MB，最多保留 3 个备份。

    Args:
        log_dir: 日志目录路径，默认为程序同目录下的 logs/。
        level: 控制台日志级别，文件始终记录 INFO 及以上。

    Returns:
        配置完成的 root logger。
    """
    if log_dir is None:
        log_dir = get_resource_path("logs")

    os.makedirs(log_dir, exist_ok=True)

    log_format = "[%(asctime)s] [%(levelname)s] [%(module)s] %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(log_format, date_format)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # 避免重复添加 handler
    if root_logger.handlers:
        return root_logger

    # 控制台 handler —— DEBUG 级别（仅开发环境有效）
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # 文件 handler —— INFO 及以上写入日志文件
    log_file = os.path.join(log_dir, "screenocr.log")
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    return root_logger
