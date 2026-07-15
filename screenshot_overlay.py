# -*- coding: utf-8 -*-
"""截图遮罩层模块。

全屏半透明遮罩层，覆盖所有显示器，支持鼠标拖拽矩形选框、
放大镜跟随、Enter/Esc/双击确认与取消截图。

参考：截图OCR工具AI开发约束文档 v2.0 §6.1
"""

import logging
import tkinter as tk
from typing import Optional

from PIL import Image

from magnifier import Magnifier
from selection_box import SelectionBox, SelectionState

logger = logging.getLogger(__name__)


class ScreenshotOverlay:
    """全屏截图遮罩层。

    快捷键触发后创建全屏 tkinter 窗口，显示半透明黑色遮罩。
    用户通过鼠标拖拽选择截图区域，支持放大镜和实时尺寸标签。

    使用方式:
        overlay = ScreenshotOverlay(config)
        result = overlay.run()   # 阻塞，返回 PIL Image 或 None
    """

    def __init__(self, config: dict) -> None:
        """初始化截图遮罩层。

        Args:
            config: 配置字典，需包含 border_color, mask_alpha,
                    magnifier_size, magnifier_scale 等键。
        """
        self._config = config

        # 全屏截图
        self._screenshot: Optional[Image.Image] = None

        # 结果
        self._result_image: Optional[Image.Image] = None

        # Tkinter 组件
        self._root: Optional[tk.Tk] = None
        self._canvas: Optional[tk.Canvas] = None
        self._selection: Optional[SelectionBox] = None
        self._magnifier: Optional[Magnifier] = None

        # DPI 缩放
        self._dpi_scale: float = 1.0

    # ------------------------------------------------------------------
    # 公开 API
    # ------------------------------------------------------------------

    def run(self) -> Optional[Image.Image]:
        """启动截图遮罩层（阻塞当前线程）。

        进入截图模式，等待用户完成选框操作并确认或取消。

        Returns:
            选中的截图区域（PIL Image），取消则返回 None。
        """
        from utils import get_screen_scale_factor

        self._dpi_scale = get_screen_scale_factor()

        # 捕获全屏截图（物理像素）
        try:
            from PIL import ImageGrab
            self._screenshot = ImageGrab.grab(all_screens=True)
        except Exception as exc:
            logger.error("全屏截图失败: %s", exc, exc_info=True)
            return None

        # 构建 tkinter UI
        self._build_overlay()

        # 阻塞式事件循环
        self._root.mainloop()

        return self._result_image

    # ------------------------------------------------------------------
    # 内部：构建 UI
    # ------------------------------------------------------------------

    def _build_overlay(self) -> None:
        """创建全屏遮罩层窗口。"""
        self._root = tk.Tk()
        self._root.title("ScreenOCR Screenshot")
        self._root.overrideredirect(True)
        self._root.attributes("-topmost", True)

        # 窗口透明度
        mask_alpha = self._config.get("mask_alpha", 0.3)
        self._root.attributes("-alpha", float(mask_alpha))
        self._root.configure(bg="black")

        # 获取所有显示器虚拟桌面范围
        screen_left = self._root.winfo_vrootx()
        screen_top = self._root.winfo_vrooty()
        screen_w = self._root.winfo_vrootwidth()
        screen_h = self._root.winfo_vrootheight()

        self._root.geometry(f"{screen_w}x{screen_h}+{screen_left}+{screen_top}")

        # 全屏 Canvas
        self._canvas = tk.Canvas(
            self._root,
            width=screen_w,
            height=screen_h,
            highlightthickness=0,
            bg="black",
            cursor="crosshair",
        )
        self._canvas.pack(fill="both", expand=True)

        # 选框
        border_color = self._config.get("selection_border_color", "#0096FF")
        self._selection = SelectionBox(self._canvas, border_color=border_color)

        # 放大镜
        mag_scale = self._config.get("magnifier_scale", 2)
        mag_size = self._config.get("magnifier_size", 120)
        self._magnifier = Magnifier(
            self._root,
            scale=int(mag_scale),
            size=int(mag_size),
        )

        # 绑定事件
        self._bind_events()

    def _bind_events(self) -> None:
        """绑定鼠标和键盘事件。"""
        # 鼠标事件
        self._canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self._canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self._canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        self._canvas.bind("<Double-Button-1>", self._on_double_click)
        self._canvas.bind("<ButtonPress-3>", self._on_cancel)
        self._canvas.bind("<Motion>", self._on_mouse_move)

        # 键盘事件
        self._root.bind("<Return>", self._on_confirm)
        self._root.bind("<Escape>", self._on_cancel)

    # ------------------------------------------------------------------
    # 内部：事件处理
    # ------------------------------------------------------------------

    def _on_mouse_down(self, event: tk.Event) -> None:
        """鼠标左键按下 → 开始选框绘制，或开始拖拽调整手柄。"""
        x, y = event.x, event.y

        # 若在调整状态且命中手柄，开始拖拽手柄
        if self._selection.state == SelectionState.ADJUSTING:
            handle = self._selection.hit_test_handle(x, y)
            if handle is not None:
                self._selection.start_handle_drag(handle, x, y)
                return

            # 命中选择框内部 → 可以整体移动（暂不实现移动，直接绘制新框）
            if self._selection.hit_test_box(x, y):
                # 在调整状态下再次点击选框内部：重新开始选择
                pass

        # 开始新的选框绘制
        self._selection.clear()
        self._selection.start_selection(x, y)

    def _on_mouse_drag(self, event: tk.Event) -> None:
        """鼠标拖拽 → 更新选框或调整手柄。"""
        x, y = event.x, event.y

        if self._selection._active_handle is not None:
            self._selection.update_handle_drag(x, y)
        elif self._selection.state == SelectionState.DRAWING:
            self._selection.update_selection(x, y)

    def _on_mouse_up(self, event: tk.Event) -> None:
        """鼠标左键释放 → 结束绘制或结束手柄拖拽。"""
        if self._selection._active_handle is not None:
            self._selection.end_handle_drag()
        else:
            self._selection.end_selection()

    def _on_mouse_move(self, event: tk.Event) -> None:
        """鼠标移动 → 更新放大镜和光标。"""
        x, y = event.x, event.y

        # 更新光标样式
        cursor = self._selection.get_cursor_for_position(x, y)
        self._canvas.config(cursor=cursor)

        # 更新放大镜
        if self._magnifier is not None and self._screenshot is not None:
            # 坐标转换：逻辑坐标 → 物理像素坐标
            from utils import logical_to_physical
            px, py = logical_to_physical(x, y, self._dpi_scale)
            try:
                self._magnifier.update(px, py, self._screenshot)
                self._magnifier.show()
            except Exception:
                pass

    def _on_double_click(self, event: tk.Event) -> None:
        """鼠标左键双击 → 确认截图。"""
        if self._selection.double_click():
            self._confirm()

    def _on_confirm(self, event: Optional[tk.Event] = None) -> None:
        """Enter 键 → 确认截图。"""
        if self._selection.state == SelectionState.ADJUSTING:
            self._confirm()

    def _on_cancel(self, event: Optional[tk.Event] = None) -> None:
        """Esc / 右键 → 取消截图。"""
        self._result_image = None
        self._cleanup()
        self._root.quit()

    # ------------------------------------------------------------------
    # 内部：确认流程
    # ------------------------------------------------------------------

    def _confirm(self) -> None:
        """确认选框，截取区域图像。"""
        left, top, right, bottom = self._selection.rect

        w = right - left
        h = bottom - top
        if w < SelectionBox.MIN_SELECTION or h < SelectionBox.MIN_SELECTION:
            return

        # 逻辑坐标 → 物理像素坐标（用于截图）
        from utils import logical_to_physical

        physical_left, physical_top = logical_to_physical(
            left, top, self._dpi_scale
        )
        physical_right, physical_bottom = logical_to_physical(
            right, bottom, self._dpi_scale
        )

        try:
            from PIL import ImageGrab

            self._result_image = ImageGrab.grab(
                bbox=(physical_left, physical_top, physical_right, physical_bottom),
                all_screens=True,
            )
            logger.info(
                "截图区域确认：(%d,%d)-(%d,%d) → (%d,%d)-(%d,%d)",
                left, top, right, bottom,
                physical_left, physical_top, physical_right, physical_bottom,
            )
        except Exception as exc:
            logger.error("区域截图失败: %s", exc, exc_info=True)
            self._result_image = None

        self._cleanup()
        self._root.quit()

    # ------------------------------------------------------------------
    # 内部：清理
    # ------------------------------------------------------------------

    def _cleanup(self) -> None:
        """销毁所有临时窗口和图像对象。"""
        if self._magnifier is not None:
            self._magnifier.destroy()
            self._magnifier = None

        if self._selection is not None:
            self._selection.clear()
            self._selection = None

        self._screenshot = None

        try:
            if self._root is not None:
                self._root.destroy()
        except Exception:
            pass
