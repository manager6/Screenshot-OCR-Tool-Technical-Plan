# -*- coding: utf-8 -*-
"""图标生成器 —— 生成程序所需的四种状态图标（.ico 格式）。

用法：python generate_icons.py
"""

import os

from PIL import Image, ImageDraw


def _draw_icon(canvas: Image.Image, color: str, letter: str = "") -> Image.Image:
    """在 32x32 画布上绘制一个带字母的圆形图标。

    Args:
        canvas: 32x32 RGBA 画布。
        color: 圆形颜色（十六进制）。
        letter: 中心字母。

    Returns:
        绘制完成的 Image 对象。
    """
    draw = ImageDraw.Draw(canvas)

    # 圆形背景
    draw.ellipse([(2, 2), (29, 29)], fill=color)

    # OCR 文字扫描横条
    draw.rectangle([6, 12, 25, 14], fill="white")
    draw.rectangle([8, 16, 23, 18], fill="white")
    draw.rectangle([6, 20, 25, 22], fill="white")

    if letter:
        draw.text((11, 1), letter, fill="white")

    return canvas


def generate_icons(output_dir: str = "assets") -> None:
    """生成四种托盘图标。

    - icon.ico：正常状态（蓝色 N）
    - icon_screenshot.ico：截图模式（青色 S）
    - icon_loading.ico：识别中状态（橙色 L）
    - icon_error.ico：错误状态（红色 E）

    Args:
        output_dir: 图标输出目录。
    """
    os.makedirs(output_dir, exist_ok=True)

    specs = [
        ("icon.ico", "#4285F4", "N"),              # 蓝色 — 正常
        ("icon_screenshot.ico", "#00BCD4", "S"),    # 青色 — 截图
        ("icon_loading.ico", "#FBBC04", "L"),       # 橙色 — 加载中
        ("icon_error.ico", "#EA4335", "E"),         # 红色 — 错误
    ]

    for filename, color, letter in specs:
        img = Image.new("RGBA", (32, 32), color=(0, 0, 0, 0))
        _draw_icon(img, color, letter)
        path = os.path.join(output_dir, filename)
        img.save(path, format="ICO", sizes=[(32, 32)])
        print(f"已生成: {path}")


if __name__ == "__main__":
    generate_icons()
