# -*- coding: utf-8 -*-
"""矩形选框模块 —— 单元测试。

覆盖场景：
- 选框绘制流程（start → update → end）
- 正向/反向拖拽
- 选框尺寸计算
- 调整手柄命中检测
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from selection_box import HandlePosition, SelectionBox, SelectionState


class FakeCanvas:
    """模拟 tkinter Canvas。"""

    def __init__(self) -> None:
        self._width = 1920
        self._height = 1080
        self._objects: list = []
        self._tags: dict = {}

    def winfo_width(self) -> int:
        return self._width

    def winfo_height(self) -> int:
        return self._height

    def delete(self, *tags: str) -> None:
        for tag in tags:
            self._tags.pop(tag, None)

    def create_rectangle(self, *args: object, **kwargs: object) -> int:
        self._objects.append(("rectangle", args, kwargs))
        return len(self._objects) - 1

    def create_line(self, *args: object, **kwargs: object) -> int:
        self._objects.append(("line", args, kwargs))
        return len(self._objects) - 1

    def create_text(self, *args: object, **kwargs: object) -> int:
        self._objects.append(("text", args, kwargs))
        return len(self._objects) - 1


@pytest.fixture
def canvas() -> FakeCanvas:
    return FakeCanvas()


@pytest.fixture
def box(canvas: FakeCanvas) -> SelectionBox:
    return SelectionBox(canvas)  # type: ignore[arg-type]


class TestSelectionFlow:
    """选框绘制流程测试。"""

    def test_initial_state_idle(self, box: SelectionBox) -> None:
        """初始状态为 IDLE。"""
        assert box.state == SelectionState.IDLE

    def test_start_selection_enters_drawing(self, box: SelectionBox) -> None:
        """start_selection 进入 DRAWING 状态。"""
        box.start_selection(100, 200)
        assert box.state == SelectionState.DRAWING
        assert box.start_x == 100
        assert box.start_y == 200

    def test_update_selection_updates_end(self, box: SelectionBox) -> None:
        """拖拽时 update_selection 更新终点。"""
        box.start_selection(100, 200)
        box.update_selection(300, 400)
        assert box.end_x == 300
        assert box.end_y == 400

    def test_end_selection_enters_adjusting(self, box: SelectionBox) -> None:
        """释放鼠标后进入 ADJUSTING 状态（选框足够大时）。"""
        box.start_selection(100, 100)
        box.update_selection(500, 400)
        box.end_selection()
        assert box.state == SelectionState.ADJUSTING

    def test_end_selection_clears_if_too_small(self, box: SelectionBox) -> None:
        """选框太小时清除。"""
        box.start_selection(100, 100)
        box.update_selection(105, 105)  # 5px，小于 MIN_SELECTION
        box.end_selection()
        assert box.state == SelectionState.IDLE

    def test_clear_resets_state(self, box: SelectionBox) -> None:
        """clear() 重置为 IDLE。"""
        box.start_selection(100, 100)
        box.update_selection(300, 300)
        box.clear()
        assert box.state == SelectionState.IDLE


class TestRectCalculation:
    """选框坐标计算测试。"""

    def test_normal_drag(self, box: SelectionBox) -> None:
        """正向拖拽：左上到右下。"""
        box.start_selection(100, 200)
        box.update_selection(400, 500)
        assert box.rect == (100, 200, 400, 500)
        assert box.width == 300
        assert box.height == 300

    def test_reverse_drag(self, box: SelectionBox) -> None:
        """反向拖拽：右下到左上——rect 应规范化。"""
        box.start_selection(400, 500)
        box.update_selection(100, 200)
        assert box.rect == (100, 200, 400, 500)
        assert box.width == 300
        assert box.height == 300

    def test_is_valid_true(self, box: SelectionBox) -> None:
        """选框 >= MIN_SELECTION 时 is_valid 为 True。"""
        box.start_selection(100, 100)
        box.update_selection(200, 200)
        assert box.is_valid is True

    def test_is_valid_false(self, box: SelectionBox) -> None:
        """选框 < MIN_SELECTION 时 is_valid 为 False。"""
        box.start_selection(100, 100)
        box.update_selection(105, 105)
        assert box.is_valid is False


class TestHandles:
    """调整手柄测试。"""

    @pytest.fixture
    def adjusted_box(self, canvas: FakeCanvas) -> SelectionBox:
        """进入调整状态的选框。"""
        box = SelectionBox(canvas)  # type: ignore[arg-type]
        box.start_selection(100, 100)
        box.update_selection(500, 400)
        box.end_selection()
        return box

    def test_hit_test_handle_top_left(
        self, adjusted_box: SelectionBox
    ) -> None:
        """命中左上角手柄。"""
        result = adjusted_box.hit_test_handle(100, 100)
        assert result == HandlePosition.TOP_LEFT

    def test_hit_test_handle_bottom_right(
        self, adjusted_box: SelectionBox
    ) -> None:
        """命中右下角手柄。"""
        result = adjusted_box.hit_test_handle(500, 400)
        assert result == HandlePosition.BOTTOM_RIGHT

    def test_hit_test_handle_miss(self, adjusted_box: SelectionBox) -> None:
        """未命中任何手柄。"""
        result = adjusted_box.hit_test_handle(600, 600)
        assert result is None

    def test_hit_test_box_inside(self, adjusted_box: SelectionBox) -> None:
        """选框内部命中。"""
        assert adjusted_box.hit_test_box(300, 250) is True

    def test_hit_test_box_outside(self, adjusted_box: SelectionBox) -> None:
        """选框外部未命中。"""
        assert adjusted_box.hit_test_box(0, 0) is False

    def test_handle_drag_updates_coords(
        self, adjusted_box: SelectionBox
    ) -> None:
        """拖拽手柄更新坐标。"""
        adjusted_box.start_handle_drag(HandlePosition.TOP_LEFT, 100, 100)
        adjusted_box.update_handle_drag(50, 50)  # 向左上各拖 50
        left, top, _right, _bottom = adjusted_box.rect
        # end_x / end_y 是左上角（经过 end_selection 的规范化交换）
        assert left == 50
        assert top == 50
