# -*- coding: utf-8 -*-
"""放大镜模块。

在截图模式下跟随鼠标显示光标的局部放大视图，包含十字准星和 RGB 色值。
使用独立的 tkinter.Toplevel 窗口作为容器，置于所有窗口最上层。

参考：截图OCR工具AI开发约束文档 v2.0 §6.3
"""

import tkinter as tk
from typing import Optional

from PIL import Image

try:
    from PIL import ImageTk
except ImportError:
    ImageTk = None  # type: ignore[assignment]


class Magnifier:
    """截图放大镜。

    显示鼠标光标周围区域的 2× 放大视图，中心有红色十字准星，
    底部有当前像素 RGB 色值标签。

    Attributes:
        scale: 放大倍数。
        size: 窗口像素尺寸。
        capture_size: 原始截取区域尺寸（size / scale）。
    """

    def __init__(
        self,
        parent: tk.Tk,
        scale: int = 2,
        size: int = 120,
    ) -> None:
        """初始化放大镜窗口。

        Args:
            parent: 父 tkinter 窗口。
            scale: 放大倍数（默认 2）。
            size: 放大镜窗口尺寸（像素，默认 120）。
        """
        self.parent: tk.Tk = parent
        self.scale: int = scale
        self.size: int = size
        self.capture_size: int = size // scale

        self._photo: Optional[ImageTk.PhotoImage] = None

        # 创建独立窗口
        self.window = tk.Toplevel(parent)
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.geometry(f"{size}x{size}")

        # 画布：放大后的图像 + 十字准星
        self.canvas = tk.Canvas(
            self.window,
            width=size,
            height=size,
            highlightthickness=0,
            bg="black",
        )
        self.canvas.pack()

        # RGB 值标签（覆盖在画布左上角）
        self.label = tk.Label(
            self.window,
            text="R:0 G:0 B:0",
            bg="black",
            fg="white",
            font=("微软雅黑", 8),
        )
        self.label.place(x=0, y=0)

        self.window.withdraw()  # 初始隐藏

    # ------------------------------------------------------------------
    # 公开 API
    # ------------------------------------------------------------------

    def update(self, x: int, y: int, screenshot: Image.Image) -> None:
        """更新放大镜显示。

        截取光标周围区域，放大显示，并绘制十字准星和 RGB 值。

        Args:
            x: 鼠标逻辑 x 坐标（相对于截图）。
            y: 鼠标逻辑 y 坐标（相对于截图）。
            screenshot: 当前全屏幕截图（PIL Image）。
        """
        if ImageTk is None:
            return

        # 计算截取区域
        half = self.capture_size // 2
        left = max(0, x - half)
        top = max(0, y - half)
        right = min(screenshot.width, left + self.capture_size)
        bottom = min(screenshot.height, top + self.capture_size)

        # 修正左侧和顶部偏移
        left = max(0, right - self.capture_size)
        top = max(0, bottom - self.capture_size)

        try:
            region = screenshot.crop((left, top, right, bottom))
            zoomed = region.resize((self.size, self.size), Image.NEAREST)
        except Exception:
            return

        self._photo = ImageTk.PhotoImage(zoomed)

        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self._photo)

        # 十字准星
        center = self.size // 2
        self.canvas.create_line(center, 0, center, self.size, fill="red", width=1)
        self.canvas.create_line(0, center, self.size, center, fill="red", width=1)

        # RGB 色值
        if 0 <= x < screenshot.width and 0 <= y < screenshot.height:
            try:
                pixel = screenshot.getpixel((x, y))
                if isinstance(pixel, tuple) and len(pixel) >= 3:
                    self.label.config(
                        text=f"R:{pixel[0]} G:{pixel[1]} B:{pixel[2]}"
                    )
            except Exception:
                pass

        self.lift()

        # 更新窗口位置
        self._reposition(x, y)

    def show(self) -> None:
        """显示放大镜窗口。"""
        self.window.deiconify()
        self.lift()

    def hide(self) -> None:
        """隐藏放大镜窗口。"""
        self.window.withdraw()

    def destroy(self) -> None:
        """销毁放大镜窗口。"""
        try:
            self.window.destroy()
        except Exception:
            pass

    def lift(self) -> None:
        """将放大镜窗口提升到最顶层。"""
        try:
            self.window.lift()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------

    def _reposition(self, mouse_x: int, mouse_y: int) -> None:
        """智能调整放大镜窗口位置，确保不超出屏幕边界。

        Args:
            mouse_x: 鼠标在屏幕上的 x 坐标。
            mouse_y: 鼠标在屏幕上的 y 坐标。
        """
        screen_w = self.parent.winfo_screenwidth()
        screen_h = self.parent.winfo_screenheight()

        # 默认放在右下
        x = mouse_x + 20
        y = mouse_y + 20

        if x + self.size > screen_w:
            x = mouse_x - self.size - 20
        if y + self.size > screen_h:
            y = mouse_y - self.size - 20

        # 兜底：不超出屏幕
        x = max(0, min(x, screen_w - self.size))
        y = max(0, min(y, screen_h - self.size))

        try:
            self.window.geometry(f"+{x}+{y}")
        except Exception:
            pass
