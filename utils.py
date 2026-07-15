# -*- coding: utf-8 -*-
"""工具函数模块 —— 资源路径处理、日志配置、DPI 缩放处理。

提供 PyInstaller 打包环境下的资源文件路径解析，统一的日志配置
（按日期轮转，单文件 ≤10MB，保留 3 个备份），以及 Windows DPI 缩放
坐标转换函数。
"""

import ctypes
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from typing import Optional, Tuple


# ------------------------------------------------------------------
# 资源路径
# ------------------------------------------------------------------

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


# ------------------------------------------------------------------
# 日志
# ------------------------------------------------------------------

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

    if root_logger.handlers:
        return root_logger

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    log_file = os.path.join(log_dir, "screenocr.log")
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    return root_logger


# ------------------------------------------------------------------
# DPI 缩放处理（§6.4）
# ------------------------------------------------------------------

def get_screen_scale_factor() -> float:
    """获取 Windows 屏幕 DPI 缩放比例。

    tkinter 获取的坐标是缩放后的逻辑坐标，而 PIL.ImageGrab.grab()
    需要物理像素坐标。此函数返回逻辑像素到物理像素的缩放倍数。

    Returns:
        缩放因子（1.0 = 100%, 1.25 = 125%, 1.5 = 150%）。
    """
    try:
        user32 = ctypes.windll.user32
        user32.SetProcessDPIAware()

        hdc = user32.GetDC(0)
        # DESKTOPHORZRES (118) / DESKTOPVERTRES (117)
        real_width = ctypes.windll.gdi32.GetDeviceCaps(hdc, 118)
        real_height = ctypes.windll.gdi32.GetDeviceCaps(hdc, 117)
        user32.ReleaseDC(0, hdc)

        screen_width = user32.GetSystemMetrics(0)
        screen_height = user32.GetSystemMetrics(1)

        if screen_width == 0:
            return 1.0
        return real_width / screen_width
    except Exception:
        return 1.0


def logical_to_physical(x: int, y: int, scale: float) -> Tuple[int, int]:
    """将逻辑坐标（tkinter 获取）转换为物理像素坐标。

    Args:
        x: 逻辑 x 坐标。
        y: 逻辑 y 坐标。
        scale: DPI 缩放因子。

    Returns:
        (physical_x, physical_y) 物理像素坐标。
    """
    return int(x * scale), int(y * scale)


def physical_to_logical(x: int, y: int, scale: float) -> Tuple[int, int]:
    """将物理像素坐标转换为逻辑坐标。

    Args:
        x: 物理 x 坐标。
        y: 物理 y 坐标。
        scale: DPI 缩放因子。

    Returns:
        (logical_x, logical_y) 逻辑坐标。
    """
    return int(x / scale), int(y / scale)
