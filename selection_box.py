# -*- coding: utf-8 -*-
"""矩形选框模块。

在截图遮罩层 Canvas 上管理矩形选框的绘制、拖拽调整和尺寸标签。
支持反向拖拽（从右下往左上拖）、8 方向调整手柄、实时尺寸显示。

参考：截图OCR工具AI开发约束文档 v2.0 §6.2
"""

import tkinter as tk
from enum import Enum, auto
from typing import Optional, Tuple, Union

CANVAS_TAG = "selection"
MASK_TAG = "mask"
_LABEL_TAG = "size_label"
_HANDLE_TAG = "handle"


class SelectionState(Enum):
    """选框状态。"""
    IDLE = auto()        # 未开始选择
    DRAWING = auto()     # 正在拖拽绘制
    ADJUSTING = auto()   # 选框已确定，可调整


class HandlePosition(Enum):
    """调整手柄位置。"""
    TOP_LEFT = auto()
    TOP = auto()
    TOP_RIGHT = auto()
    RIGHT = auto()
    BOTTOM_RIGHT = auto()
    BOTTOM = auto()
    BOTTOM_LEFT = auto()
    LEFT = auto()


class SelectionBox:
    """矩形选框管理器。

    在 tkinter Canvas 上绘制半透明遮罩和亮蓝色选框边框。
    支持拖拽绘制、8 方向调整手柄、实时尺寸标签。

    Attributes:
        canvas: tkinter Canvas 组件。
        border_color: 选框边框颜色（十六进制）。
        handle_size: 调整手柄尺寸（像素）。
        min_size: 选框最小尺寸（像素），防止过小选框。
        state: 当前选框状态。
        start_x / start_y: 绘制起始坐标。
        end_x / end_y: 绘制终点坐标。
    """

    HANDLE_SIZE: int = 8
    MIN_SELECTION: int = 10
    LABEL_OFFSET: int = 6

    def __init__(
        self,
        canvas: tk.Canvas,
        border_color: str = "#0096FF",
    ) -> None:
        """初始化选框管理器。

        Args:
            canvas: 用于绘制选框的 Canvas。
            border_color: 选框边框颜色。
        """
        self.canvas: tk.Canvas = canvas
        self.border_color: str = border_color
        self.state: SelectionState = SelectionState.IDLE
        self.start_x: int = 0
        self.start_y: int = 0
        self.end_x: int = 0
        self.end_y: int = 0

        # 调整状态
        self._active_handle: Optional[HandlePosition] = None
        self._drag_anchor_x: int = 0
        self._drag_anchor_y: int = 0
        self._drag_anchor_box: Tuple[int, int, int, int] = (0, 0, 0, 0)

    # ------------------------------------------------------------------
    # 公开属性
    # ------------------------------------------------------------------

    @property
    def rect(self) -> Tuple[int, int, int, int]:
        """返回规范化后的选框 (left, top, right, bottom)。"""
        left = min(self.start_x, self.end_x)
        top = min(self.start_y, self.end_y)
        right = max(self.start_x, self.end_x)
        bottom = max(self.start_y, self.end_y)
        return (left, top, right, bottom)

    @property
    def width(self) -> int:
        """选框宽度（像素）。"""
        left, _, right, _ = self.rect
        return right - left

    @property
    def height(self) -> int:
        """选框高度（像素）。"""
        _, top, _, bottom = self.rect
        return bottom - top

    @property
    def is_valid(self) -> bool:
        """选框是否足够大。"""
        return (
            abs(self.start_x - self.end_x) >= self.MIN_SELECTION
            and abs(self.start_y - self.end_y) >= self.MIN_SELECTION
        )

    # ------------------------------------------------------------------
    # 绘制流程
    # ------------------------------------------------------------------

    def start_selection(self, x: int, y: int) -> None:
        """开始选框绘制（鼠标按下时调用）。

        Args:
            x: 鼠标 x 坐标。
            y: 鼠标 y 坐标。
        """
        self.state = SelectionState.DRAWING
        self.start_x = x
        self.start_y = y
        self.end_x = x
        self.end_y = y

    def update_selection(self, x: int, y: int) -> None:
        """更新选框终点（鼠标拖拽时调用）。

        Args:
            x: 当前鼠标 x 坐标。
            y: 当前鼠标 y 坐标。
        """
        if self.state != SelectionState.DRAWING:
            return
        self.end_x = x
        self.end_y = y
        self._redraw()

    def end_selection(self) -> None:
        """结束绘制（鼠标释放时调用），切换到调整状态。"""
        if self.state != SelectionState.DRAWING:
            return

        # 确保规范化坐标
        x1, y1, x2, y2 = self.rect
        self.start_x, self.start_y = x2, y2
        self.end_x, self.end_y = x1, y1

        if self.is_valid:
            self.state = SelectionState.ADJUSTING
        else:
            self.clear()
        self._redraw()

    def double_click(self) -> bool:
        """处理双击事件，判断是否在选框内。

        Returns:
            True 表示双击在选框内部（应确认截图）。
        """
        return self.state == SelectionState.ADJUSTING

    def clear(self) -> None:
        """清除选框并重置状态。"""
        self.state = SelectionState.IDLE
        self.start_x = self.start_y = 0
        self.end_x = self.end_y = 0
        self._active_handle = None
        self._clear_canvas()

    # ------------------------------------------------------------------
    # 调整手柄
    # ------------------------------------------------------------------

    def hit_test_handle(self, x: int, y: int) -> Optional[HandlePosition]:
        """检查坐标是否命中某个调整手柄。

        Args:
            x: 鼠标 x 坐标。
            y: 鼠标 y 坐标。

        Returns:
            命中的手柄位置，未命中返回 None。
        """
        if self.state != SelectionState.ADJUSTING:
            return None

        left, top, right, bottom = self.rect
        hs = self.HANDLE_SIZE

        handles = [
            (HandlePosition.TOP_LEFT,     left - hs, top - hs, left + hs, top + hs),
            (HandlePosition.TOP,          (left + right) // 2 - hs, top - hs,
                                          (left + right) // 2 + hs, top + hs),
            (HandlePosition.TOP_RIGHT,    right - hs, top - hs, right + hs, top + hs),
            (HandlePosition.RIGHT,        right - hs, (top + bottom) // 2 - hs,
                                          right + hs, (top + bottom) // 2 + hs),
            (HandlePosition.BOTTOM_RIGHT, right - hs, bottom - hs, right + hs, bottom + hs),
            (HandlePosition.BOTTOM,       (left + right) // 2 - hs, bottom - hs,
                                          (left + right) // 2 + hs, bottom + hs),
            (HandlePosition.BOTTOM_LEFT,  left - hs, bottom - hs, left + hs, bottom + hs),
            (HandlePosition.LEFT,         left - hs, (top + bottom) // 2 - hs,
                                          left + hs, (top + bottom) // 2 + hs),
        ]

        for handle, hx1, hy1, hx2, hy2 in handles:
            if hx1 <= x <= hx2 and hy1 <= y <= hy2:
                return handle
        return None

    def hit_test_box(self, x: int, y: int) -> bool:
        """检查坐标是否在选框内部。

        Args:
            x: 鼠标 x 坐标。
            y: 鼠标 y 坐标。

        Returns:
            True 表示命中选框内部。
        """
        left, top, right, bottom = self.rect
        return left <= x <= right and top <= y <= bottom

    def start_handle_drag(self, handle: HandlePosition, x: int, y: int) -> None:
        """开始拖拽调整手柄。

        Args:
            handle: 被拖拽的手柄位置。
            x: 鼠标 x 坐标。
            y: 鼠标 y 坐标。
        """
        self._active_handle = handle
        self._drag_anchor_x = x
        self._drag_anchor_y = y
        left, top, right, bottom = self.rect
        self._drag_anchor_box = (left, top, right, bottom)

    def update_handle_drag(self, x: int, y: int) -> None:
        """拖拽调整手柄时更新选框坐标。

        Args:
            x: 当前鼠标 x 坐标。
            y: 当前鼠标 y 坐标。
        """
        if self._active_handle is None:
            return

        dx = x - self._drag_anchor_x
        dy = y - self._drag_anchor_y
        left, top, right, bottom = self._drag_anchor_box

        handle = self._active_handle
        if handle in (HandlePosition.TOP_LEFT, HandlePosition.LEFT, HandlePosition.BOTTOM_LEFT):
            self.end_x = left + dx
        if handle in (HandlePosition.TOP_RIGHT, HandlePosition.RIGHT, HandlePosition.BOTTOM_RIGHT):
            self.start_x = right + dx
        if handle in (HandlePosition.TOP_LEFT, HandlePosition.TOP, HandlePosition.TOP_RIGHT):
            self.end_y = top + dy
        if handle in (HandlePosition.BOTTOM_LEFT, HandlePosition.BOTTOM, HandlePosition.BOTTOM_RIGHT):
            self.start_y = bottom + dy

        # 确保坐标在画布范围内
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        self.start_x = max(0, min(self.start_x, canvas_w))
        self.start_y = max(0, min(self.start_y, canvas_h))
        self.end_x = max(0, min(self.end_x, canvas_w))
        self.end_y = max(0, min(self.end_y, canvas_h))

        self._redraw()

    def end_handle_drag(self) -> None:
        """结束手柄拖拽。"""
        self._active_handle = None

    def get_cursor_for_position(self, x: int, y: int) -> str:
        """根据鼠标位置返回合适的光标样式。

        Args:
            x: 鼠标 x 坐标。
            y: 鼠标 y 坐标。

        Returns:
            tkinter 光标名称。
        """
        handle = self.hit_test_handle(x, y)
        if handle is None:
            if self.hit_test_box(x, y):
                return "fleur"  # 移动光标
            return "crosshair"

        cursor_map = {
            HandlePosition.TOP_LEFT: "size_nw_se",
            HandlePosition.BOTTOM_RIGHT: "size_nw_se",
            HandlePosition.TOP_RIGHT: "size_ne_sw",
            HandlePosition.BOTTOM_LEFT: "size_ne_sw",
            HandlePosition.TOP: "size_ns",
            HandlePosition.BOTTOM: "size_ns",
            HandlePosition.LEFT: "size_we",
            HandlePosition.RIGHT: "size_we",
        }
        return cursor_map.get(handle, "crosshair")

    # ------------------------------------------------------------------
    # 绘制
    # ------------------------------------------------------------------

    def _redraw(self) -> None:
        """重绘全部选框元素：遮罩、边框、延长线、手柄、尺寸标签。"""
        self._clear_canvas()

        left, top, right, bottom = self.rect
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()

        if canvas_w <= 1 or canvas_h <= 1:
            return

        # 遮罩（外部 4 个矩形，使用 stipple 模拟半透明）
        self.canvas.create_rectangle(
            0, 0, canvas_w, top,
            fill="black", stipple="gray50", outline="", tags=MASK_TAG,
        )
        self.canvas.create_rectangle(
            0, bottom, canvas_w, canvas_h,
            fill="black", stipple="gray50", outline="", tags=MASK_TAG,
        )
        self.canvas.create_rectangle(
            0, top, left, bottom,
            fill="black", stipple="gray50", outline="", tags=MASK_TAG,
        )
        self.canvas.create_rectangle(
            right, top, canvas_w, bottom,
            fill="black", stipple="gray50", outline="", tags=MASK_TAG,
        )

        # 选框边框（亮蓝色，2px）
        self.canvas.create_rectangle(
            left, top, right, bottom,
            outline=self.border_color, width=2, tags=CANVAS_TAG,
        )

        # 四角延长线（4px）
        ext = 4
        corners = [
            (left - ext, top, left, top),                # 左上横
            (left, top - ext, left, top),                # 左上竖
            (right, top - ext, right, top),              # 右上竖
            (right + ext, top, right, top),              # 右上横
            (right + ext, bottom, right, bottom),        # 右下横
            (right, bottom + ext, right, bottom),        # 右下竖
            (left, bottom + ext, left, bottom),          # 左下竖
            (left - ext, bottom, left, bottom),          # 左下横
        ]
        for x1, y1, x2, y2 in corners:
            self.canvas.create_line(
                x1, y1, x2, y2,
                fill=self.border_color, width=2, tags=CANVAS_TAG,
            )

        # 调整手柄（白色方块，调整状态下显示）
        if self.state == SelectionState.ADJUSTING:
            self._draw_handles(left, top, right, bottom)

        # 尺寸标签
        self._draw_size_label(left, top, right, bottom)

    def _draw_handles(self, left: int, top: int, right: int, bottom: int) -> None:
        """绘制 8 个白色调整手柄。

        Args:
            left, top, right, bottom: 选框坐标。
        """
        hs = self.HANDLE_SIZE
        # 四角
        corners = [
            (left, top),
            (right, top),
            (right, bottom),
            (left, bottom),
        ]
        for cx, cy in corners:
            self.canvas.create_rectangle(
                cx - hs, cy - hs, cx + hs, cy + hs,
                fill="white", outline="black", width=1, tags=_HANDLE_TAG,
            )
        # 四边中点
        mids = [
            ((left + right) // 2, top),
            (right, (top + bottom) // 2),
            ((left + right) // 2, bottom),
            (left, (top + bottom) // 2),
        ]
        for mx, my in mids:
            self.canvas.create_rectangle(
                mx - hs, my - hs, mx + hs, my + hs,
                fill="white", outline="black", width=1, tags=_HANDLE_TAG,
            )

    def _draw_size_label(self, left: int, top: int, right: int, bottom: int) -> None:
        """绘制选框尺寸标签。

        标签显示格式：宽 × 高 px，默认放在选框左上角外侧。

        Args:
            left, top, right, bottom: 选框坐标。
        """
        w = right - left
        h = bottom - top
        text = f"{w} × {h} px"

        # 标签放在选框左上方外侧，若空间不足则放在选框内左上角
        label_x = left
        label_y = top - self.LABEL_OFFSET

        # 检查上方是否有空间
        if label_y < 20:
            label_y = top + self.LABEL_OFFSET

        self.canvas.create_text(
            label_x + 2, label_y - 2,
            text=text,
            anchor="sw",
            fill="white",
            font=("微软雅黑", 12),
            tags=_LABEL_TAG,
        )

    def _clear_canvas(self) -> None:
        """清除所有选框相关元素。"""
        for tag in (CANVAS_TAG, MASK_TAG, _LABEL_TAG, _HANDLE_TAG):
            self.canvas.delete(tag)
