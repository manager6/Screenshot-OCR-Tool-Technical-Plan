# 截图OCR工具AI开发约束文档

> **文档编号：** DOC-SCREENOCR-CONSTR-002  
> **版本：** v2.0  
> **编写日期：** 2026-07-15  
> **适用项目：** 截图OCR工具（带区域选择截图功能）  
> **文档性质：** AI辅助开发约束与规范说明  
> **参考原型：** 微信桌面版截图（Alt+A）  

---

## 目录

1. [文档概述](#1-文档概述)
2. [项目背景与目标](#2-项目背景与目标)
3. [AI开发角色与职责边界](#3-ai开发角色与职责边界)
4. [技术栈约束](#4-技术栈约束)
5. [功能需求约束](#5-功能需求约束)
6. [截图交互模块详细约束](#6-截图交互模块详细约束)
7. [OCR识别模块约束](#7-ocr识别模块约束)
8. [非功能需求约束](#8-非功能需求约束)
9. [代码质量约束](#9-代码质量约束)
10. [依赖管理约束](#10-依赖管理约束)
11. [打包与部署约束](#11-打包与部署约束)
12. [测试与验证约束](#12-测试与验证约束)
13. [异常处理约束](#13-异常处理约束)
14. [版本管理与迭代约束](#14-版本管理与迭代约束)
15. [安全与隐私约束](#15-安全与隐私约束)
16. [验收标准](#16-验收标准)
17. [附录](#17-附录)

---

## 1. 文档概述

### 1.1 编写目的

本文档面向AI开发助手，明确截图OCR工具项目的全部开发约束条件。核心变更点：从"依赖系统截图工具+剪贴板读取"模式，升级为"内置区域截图选择+即时OCR识别"模式，交互体验对标微信桌面版截图功能（Alt+A）。

### 1.2 预期读者

- AI开发助手（代码生成、架构设计、调试辅助）
- 项目开发者（代码审查、集成测试、部署维护）
- 项目管理者（进度把控、质量验收）

### 1.3 文档约定

- **【强制】**：必须严格遵守，不可协商的硬性约束
- **【建议】**：推荐遵循的最佳实践，可根据实际情况调整
- **【禁止】**：明确不允许的行为或技术选型
- 所有代码示例均以Python 3.10+为基准

---

## 2. 项目背景与目标

### 2.1 项目背景

本项目开发一款轻量级Windows桌面截图OCR工具。用户按下全局快捷键后，程序进入截图模式：全屏显示半透明遮罩，用户通过鼠标拖拽选择截图区域，选定后程序自动对选中区域进行OCR文字识别，并将识别结果写入剪贴板。交互体验对标微信桌面版截图（Alt+A快捷键触发、矩形选框、实时尺寸显示、放大镜、Enter确认/Esc取消）。

### 2.2 核心目标

| 目标项 | 具体描述 | 优先级 |
|--------|---------|--------|
| 一键截图 | 全局快捷键触发截图模式，无需借助系统截图工具 | P0 |
| 区域选择 | 支持鼠标拖拽矩形选框，实时显示尺寸 | P0 |
| 即时识别 | 选定区域后自动OCR识别，结果写入剪贴板 | P0 |
| 离线运行 | 所有OCR推理在本地完成，不依赖网络 | P0 |
| 快速响应 | 从快捷键触发到识别完成 ≤ 5秒 | P0 |
| 低资源占用 | 内存占用 ≤ 500MB，CPU占用峰值 ≤ 30% | P1 |
| 单文件部署 | 最终产物为单个.exe文件，无需安装 | P1 |
| 开机自启 | 支持配置开机自动启动 | P2 |

### 2.3 产品范围

**包含范围：**
- 全局快捷键监听与触发（默认：Alt+A）
- 全屏截图遮罩层（半透明黑色背景）
- 鼠标拖拽矩形选框交互
- 实时尺寸标签显示（宽×高像素值）
- 放大镜功能（光标处局部放大，显示RGB色值）
- 选框调整（8方向拖拽调整大小）
- Enter确认截图 / Esc取消截图 / 鼠标双击确认
- OCR文字识别（中英文）
- 识别结果写入剪贴板
- 系统通知提示
- 系统托盘常驻
- 开机自启配置

**排除范围：**
- 截图标注工具（箭头、画笔、马赛克、文字输入等）
- 截图保存到文件功能（仅复制到剪贴板）
- 多语言翻译功能
- 识别历史记录持久化
- 云端OCR服务调用
- 跨平台支持（macOS/Linux）
- 滚动截长图功能
- 窗口自动识别功能（如QQ/Snipaste的窗口检测）

---

## 3. AI开发角色与职责边界

### 3.1 AI开发助手职责

【强制】AI开发助手在参与本项目时，必须严格遵循以下职责边界：

| 职责领域 | 具体内容 | 边界说明 |
|---------|---------|---------|
| 代码生成 | 生成符合PEP 8规范的Python代码 | 不得生成未经验证的伪代码或概念性代码 |
| 架构设计 | 提供模块化的项目结构建议 | 不得引入过度设计，保持轻量级 |
| 依赖推荐 | 推荐经过社区验证的稳定版本依赖 | 不得推荐已弃用或存在已知严重漏洞的库 |
| 调试辅助 | 分析错误日志并提供修复方案 | 不得在没有日志的情况下猜测性诊断 |
| 文档编写 | 生成技术文档、README、API说明 | 文档必须与代码实现保持一致 |

### 3.2 AI开发助手禁止行为

【禁止】以下行为在AI辅助开发过程中明确禁止：

1. **禁止生成未经验证的依赖版本**：不得推荐存在已知CVE漏洞的库版本
2. **禁止生成伪代码充数**：所有生成的代码必须是可直接运行的完整实现，不得使用`# TODO: 实现XXX`占位
3. **禁止忽略异常处理**：任何涉及I/O操作、系统调用、外部库调用的代码必须包含完整的try-except块
4. **禁止硬编码路径**：所有文件路径、配置项必须通过配置文件或环境变量获取
5. **禁止生成需要管理员权限的代码**（除非功能必需且已明确说明）：全局快捷键监听应优先使用无需管理员权限的方案
6. **禁止忽略资源释放**：涉及文件句柄、网络连接、系统资源的代码必须确保正确释放
7. **禁止生成与项目无关的功能代码**：如Web服务器、数据库连接池等重型组件
8. **禁止生成阻塞主线程的截图交互**：截图遮罩层必须在独立线程运行，不得阻塞快捷键监听线程

### 3.3 人机协作流程

```
阶段1：需求确认
  ↓ AI根据本文档确认理解无误后，方可进入开发阶段
阶段2：模块开发
  ↓ AI按模块逐个生成代码，每个模块生成后需说明：
    - 该模块的职责边界
    - 输入输出接口定义
    - 异常场景处理策略
阶段3：代码审查
  ↓ 开发者审查AI生成的代码，AI根据反馈迭代修正
阶段4：集成测试
  ↓ AI协助编写测试用例，分析测试失败原因
阶段5：打包部署
  ↓ AI提供打包配置和部署脚本，确保可复现
```

---

## 4. 技术栈约束

### 4.1 编程语言与运行时

【强制】
- **语言**：Python 3.10 或更高版本
- **解释器**：CPython（禁止使用PyPy或其他Python实现）
- **编码**：源文件统一使用UTF-8编码，文件头包含 `# -*- coding: utf-8 -*-`

### 4.2 核心依赖库

【强制】以下依赖库及其版本约束必须严格遵守：

| 功能模块 | 推荐库 | 版本约束 | 选型理由 |
|---------|--------|---------|---------|
| 全局快捷键 | `pynput` | >=1.7.6 | 跨平台支持好，Windows下无需管理员权限 |
| 屏幕截图 | `Pillow` | >=10.0.0 | `ImageGrab.grab()` 支持区域截图，性能优秀 |
| GUI框架 | `tkinter` | 标准库 | 无需额外依赖，轻量级，支持全屏透明窗体 |
| OCR引擎 | `paddleocr` | >=2.7.0 | 中文精度最优，支持角度分类 |
| 剪贴板文本 | `pyperclip` | >=1.8.2 | 跨平台剪贴板文本操作 |
| 系统通知 | `plyer` | >=2.1.0 | 跨平台通知，Windows下调用系统Toast |
| 系统托盘 | `pystray` | >=0.19.4 | 轻量级托盘实现，支持图标和菜单 |
| 打包工具 | `PyInstaller` | >=6.0.0 | 社区成熟，单文件打包稳定 |

【禁止】
- 禁止使用 `keyboard` 库作为全局快捷键方案（Windows下需要管理员权限，存在安全限制）
- 禁止使用 `easyocr` 作为OCR引擎（首次启动自动下载模型，网络依赖不可控）
- 禁止使用 `win10toast`（已停止维护，存在兼容性问题）
- 禁止使用 `PyQt5/PySide6` 作为GUI方案（依赖体积过大，与轻量级定位冲突）
- 禁止使用 `opencv` 作为截图方案（引入不必要的重型依赖）

### 4.3 开发环境约束

【建议】
- 使用 `venv` 或 `conda` 创建隔离的虚拟环境
- 依赖清单通过 `requirements.txt` 管理，版本号精确到补丁版本
- 开发环境Python版本与目标部署环境一致

---

## 5. 功能需求约束

### 5.1 全局快捷键监听模块

【强制】

**FR-001 快捷键注册**
- 程序启动时自动注册全局快捷键（默认：`Alt+A`）
- 快捷键组合必须可配置，配置项存储于同目录下的 `config.json`
- 若快捷键已被系统或其他程序占用，程序应弹出通知提示并尝试使用备用快捷键

**FR-002 快捷键触发响应**
- 快捷键触发后，立即进入截图模式，启动全屏遮罩层
- 快捷键响应延迟 ≤ 100ms（从按键到遮罩层显示）
- 截图模式下，原快捷键监听应暂停，避免重复触发

**FR-003 快捷键释放**
- 程序退出或异常时必须正确注销快捷键，避免系统级残留
- 托盘菜单中提供"暂停快捷键"选项

```python
# AI生成此模块时必须包含的异常处理结构
try:
    with keyboard.GlobalHotKeys({config['screenshot_hotkey']: self.enter_screenshot_mode}) as h:
        h.join()
except Exception as e:
    logger.error(f"快捷键监听异常: {e}")
    self.show_notification("截图OCR", "快捷键监听异常，请重启程序")
```

### 5.2 截图交互模块（核心变更）

【强制】

**FR-004 截图模式进入**
- 快捷键触发后，程序立即捕获当前屏幕全屏截图（所有显示器）
- 创建全屏无边框透明窗体（`overrideredirect(True)`），覆盖所有屏幕
- 窗体背景设置为半透明黑色（alpha=0.3，RGB=0,0,0）
- 窗体在所有窗口最顶层显示（`attributes('-topmost', True)`）

**FR-005 矩形选框绘制**
- 鼠标左键按下时记录起始坐标，拖动时实时绘制矩形选框
- 选框边框颜色：亮蓝色（RGB: 0, 150, 255），线宽：2像素
- 选框内部区域保持原屏幕内容清晰可见（即遮罩层在选框内部透明或半透明）
- 选框外部区域保持半透明黑色遮罩

**FR-006 实时尺寸显示**
- 选框左上角实时显示当前选框尺寸（格式：`宽 × 高 px`）
- 尺寸标签背景：半透明黑色，文字颜色：白色，字体：微软雅黑 12px
- 标签位置：选框左上角外侧（若空间不足则显示在右上角）
- 尺寸数值随鼠标拖动实时更新（刷新率 ≥ 30fps）

**FR-007 放大镜功能**
- 鼠标光标附近显示放大镜窗口（尺寸：120×120像素）
- 放大镜放大倍数：2×（即显示光标周围60×60像素区域放大至120×120）
- 放大镜中心显示十字准星（1像素红色十字线）
- 放大镜边框：1像素灰色实线，圆角：4px
- 放大镜位置：跟随鼠标移动，默认显示在光标右下方20像素处
- 若右下方空间不足，自动调整至左下方/右上方/左上方
- 放大镜内显示当前光标指向像素的RGB色值（格式：`R:xxx G:xxx B:xxx`）

**FR-008 选框调整**
- 选框绘制完成后（鼠标左键释放），选框进入可调整状态
- 选框四边和四角显示8个调整手柄（小方块，尺寸：8×8像素，颜色：白色）
- 鼠标悬停手柄时，光标变为对应方向的双箭头（如悬停右边手柄变为左右双箭头）
- 拖拽手柄可调整选框对应边或角的位置
- 调整过程中实时更新尺寸标签和放大镜

**FR-009 截图确认与取消**
- **确认方式一**：鼠标左键双击选框内部区域
- **确认方式二**：按下 `Enter` 键
- **取消方式一**：按下 `Esc` 键
- **取消方式二**：鼠标右键单击
- 确认后，程序截取选框区域图像，退出截图模式，进入OCR识别流程
- 取消后，程序直接退出截图模式，返回待机状态

**FR-010 多显示器支持**
- 支持多显示器环境，遮罩层覆盖所有显示器
- 选框坐标基于虚拟桌面坐标系（跨显示器连续）
- 放大镜在多显示器切换时正常工作

### 5.3 剪贴板与OCR模块

【强制】

**FR-011 截图区域捕获**
- 确认选框后，使用 `PIL.ImageGrab.grab(bbox=(left, top, right, bottom))` 捕获选框区域
- 坐标必须进行DPI缩放修正（Windows显示缩放比例 ≠ 100%时）
- 捕获的图片直接传入OCR引擎，不经过剪贴板中转

**FR-012 OCR模型初始化策略**
- OCR模型在程序启动时初始化一次，全局复用
- 初始化过程应在后台线程执行，避免阻塞主线程和托盘图标显示
- 模型初始化失败时，程序应弹出错误通知并优雅退出

**FR-013 识别语言**
- 默认识别语言：中文（ch）+ 英文（en）
- 语言参数通过配置文件可修改

**FR-014 识别结果处理**
- 提取OCR结果中的纯文本，去除置信度低于0.5的识别项
- 按原文档的阅读顺序（从上到下、从左到右）拼接文本
- 去除首尾空白行，合并连续空行为单个空行
- 最终结果写入剪贴板

**FR-015 识别超时**
- 单次识别超时时间：5秒
- 超时后取消识别任务，提示"识别超时，请重试"

```python
# AI生成此模块时必须包含的模型初始化代码结构
class OCREngine:
    def __init__(self, lang='ch', use_gpu=False):
        self.lang = lang
        self.use_gpu = use_gpu
        self.ocr = None
        self._init_lock = threading.Lock()
        self._initialized = False

    def initialize(self):
        with self._init_lock:
            if self._initialized:
                return
            try:
                from paddleocr import PaddleOCR
                self.ocr = PaddleOCR(
                    use_angle_cls=True,
                    lang=self.lang,
                    use_gpu=self.use_gpu,
                    show_log=False
                )
                self._initialized = True
            except Exception as e:
                logger.error(f"OCR模型初始化失败: {e}")
                raise
```

### 5.4 剪贴板文本写入模块

【强制】

**FR-016 文本写入**
- 使用 `pyperclip.copy()` 将识别结果写入剪贴板
- 写入前对文本进行编码检查，确保无乱码
- 写入成功后触发系统通知

**FR-017 写入失败处理**
- 若剪贴板写入失败（如剪贴板被其他程序锁定），重试3次，间隔500ms
- 3次失败后，将结果写入临时文件并提示用户手动复制

### 5.5 系统通知模块

【强制】

**FR-018 通知内容**
- 识别成功："文字已复制到剪贴板（共X字）"
- 识别为空："未识别到文字，请检查截图内容"
- 截图取消："已取消截图"
- 识别超时："识别超时，请重试"
- 模型初始化失败："OCR引擎加载失败，请检查安装"

**FR-019 通知样式**
- 使用Windows原生Toast通知
- 通知显示时长：3秒
- 通知图标使用程序内置图标

### 5.6 系统托盘模块

【强制】

**FR-020 托盘图标**
- 程序启动后最小化到系统托盘
- 托盘图标右键菜单包含：
  - 截图识别（手动触发截图模式）
  - 暂停/恢复快捷键
  - 设置（打开配置文件）
  - 关于
  - 退出

**FR-021 托盘状态**
- 正常状态：显示默认图标
- 截图模式：图标变为截图状态图标或变色提示
- 识别中状态：图标变为加载动画
- 错误状态：图标变为红色警告

### 5.7 配置管理模块

【强制】

**FR-022 配置文件**
- 配置文件格式：JSON
- 配置文件路径：程序同目录下的 `config.json`
- 配置文件首次启动时若不存在，自动生成默认配置

**FR-023 配置项**

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `screenshot_hotkey` | `"<alt>+a"` | 截图全局快捷键组合 |
| `lang` | `"ch"` | OCR识别语言 |
| `use_gpu` | `false` | 是否使用GPU加速 |
| `confidence_threshold` | `0.5` | 识别置信度阈值 |
| `recognition_timeout` | `5` | 识别超时时间（秒） |
| `auto_start` | `false` | 是否开机自启 |
| `magnifier_size` | `120` | 放大镜尺寸（像素） |
| `magnifier_scale` | `2` | 放大镜放大倍数 |
| `selection_border_color` | `"#0096FF"` | 选框边框颜色 |
| `mask_alpha` | `0.3` | 遮罩层透明度（0-1） |

---

## 6. 截图交互模块详细约束

### 6.1 遮罩层实现规范

【强制】

**遮罩层技术方案：**
- 使用 `tkinter` 创建全屏无边框窗体
- 关键属性设置：
  ```python
  self.root = tk.Tk()
  self.root.overrideredirect(True)        # 无边框
  self.root.attributes('-topmost', True)    # 置顶
  self.root.attributes('-alpha', 0.3)      # 半透明
  self.root.configure(bg='black')          # 黑色背景
  ```
- 窗体尺寸覆盖所有显示器虚拟桌面范围
- 使用 `Canvas` 组件绘制选框和遮罩效果

**遮罩层视觉效果：**
- 未选框区域：半透明黑色（alpha=0.3）
- 选框区域：完全透明（显示原屏幕内容）
- 选框边框：亮蓝色实线，2像素宽
- 选框四角：额外绘制4像素延长线（视觉提示）

### 6.2 矩形选框绘制规范

【强制】

**选框绘制逻辑：**
```python
class SelectionArea:
    def __init__(self, canvas: tk.Canvas):
        self.canvas = canvas
        self.start_x = None
        self.start_y = None
        self.end_x = None
        self.end_y = None
        self.is_selecting = False
        self.is_adjusting = False

    def start_selection(self, x: int, y: int):
        """开始选框绘制"""
        self.start_x = x
        self.start_y = y
        self.end_x = x
        self.end_y = y
        self.is_selecting = True
        self.draw_selection_box()

    def update_selection(self, x: int, y: int):
        """更新选框终点"""
        if not self.is_selecting:
            return
        self.end_x = x
        self.end_y = y
        self.draw_selection_box()
        self.update_size_label()

    def draw_selection_box(self):
        """绘制选框和遮罩效果"""
        # 清除旧选框
        self.canvas.delete('selection', 'mask', 'size_label')

        # 计算选框坐标（处理反向拖拽）
        x1, y1 = min(self.start_x, self.end_x), min(self.start_y, self.end_y)
        x2, y2 = max(self.start_x, self.end_x), max(self.start_y, self.end_y)

        # 绘制半透明遮罩（选框外部区域）
        # 使用4个矩形填充选框外部区域
        screen_w = self.canvas.winfo_width()
        screen_h = self.canvas.winfo_height()

        self.canvas.create_rectangle(0, 0, screen_w, y1, fill='black', stipple='gray50', tags='mask')
        self.canvas.create_rectangle(0, y2, screen_w, screen_h, fill='black', stipple='gray50', tags='mask')
        self.canvas.create_rectangle(0, y1, x1, y2, fill='black', stipple='gray50', tags='mask')
        self.canvas.create_rectangle(x2, y1, screen_w, y2, fill='black', stipple='gray50', tags='mask')

        # 绘制选框边框
        self.canvas.create_rectangle(x1, y1, x2, y2, outline='#0096FF', width=2, tags='selection')

        # 绘制四角延长线
        line_len = 4
        self.canvas.create_line(x1-line_len, y1, x1, y1, fill='#0096FF', width=2, tags='selection')
        self.canvas.create_line(x1, y1-line_len, x1, y1, fill='#0096FF', width=2, tags='selection')
        # ... 其余三角类似
```

### 6.3 放大镜实现规范

【强制】

**放大镜技术方案：**
- 使用独立的 `tkinter.Toplevel` 窗口作为放大镜容器
- 窗口属性：`overrideredirect(True)`、无标题栏、置顶
- 窗口尺寸：120×120像素（可配置）
- 放大原理：截取光标周围60×60像素区域，使用PIL放大至120×120

**放大镜实现代码框架：**
```python
class Magnifier:
    def __init__(self, parent: tk.Tk, scale: int = 2, size: int = 120):
        self.parent = parent
        self.scale = scale
        self.size = size
        self.capture_size = size // scale
        self.window = tk.Toplevel(parent)
        self.window.overrideredirect(True)
        self.window.attributes('-topmost', True)
        self.window.geometry(f"{size}x{size}")
        self.canvas = tk.Canvas(self.window, width=size, height=size, highlightthickness=0)
        self.canvas.pack()
        self.label = tk.Label(self.window, text="R:0 G:0 B:0", 
                              bg='black', fg='white', font=('微软雅黑', 8))
        self.label.place(x=0, y=0)

    def update(self, x: int, y: int, screenshot: Image.Image):
        """更新放大镜显示"""
        # 计算截取区域（边界检查）
        left = max(0, x - self.capture_size // 2)
        top = max(0, y - self.capture_size // 2)
        right = min(screenshot.width, left + self.capture_size)
        bottom = min(screenshot.height, top + self.capture_size)

        # 截取并放大
        region = screenshot.crop((left, top, right, bottom))
        zoomed = region.resize((self.size, self.size), Image.NEAREST)

        # 转换为Tkinter可用格式
        self.photo = ImageTk.PhotoImage(zoomed)
        self.canvas.create_image(0, 0, anchor='nw', image=self.photo)

        # 绘制十字准星
        center = self.size // 2
        self.canvas.create_line(center, 0, center, self.size, fill='red', width=1)
        self.canvas.create_line(0, center, self.size, center, fill='red', width=1)

        # 更新RGB色值
        if x < screenshot.width and y < screenshot.height:
            pixel = screenshot.getpixel((x, y))
            self.label.config(text=f"R:{pixel[0]} G:{pixel[1]} B:{pixel[2]}")

        # 更新位置（跟随鼠标，智能避让）
        self.reposition(x, y)

    def reposition(self, mouse_x: int, mouse_y: int):
        """智能调整放大镜位置，避免超出屏幕"""
        # 默认位置：鼠标右下方
        x = mouse_x + 20
        y = mouse_y + 20

        # 边界检查与调整
        screen_w = self.parent.winfo_screenwidth()
        screen_h = self.parent.winfo_screenheight()

        if x + self.size > screen_w:
            x = mouse_x - self.size - 20
        if y + self.size > screen_h:
            y = mouse_y - self.size - 20

        self.window.geometry(f"+{x}+{y}")
```

### 6.4 DPI缩放处理规范

【强制】

Windows系统存在显示缩放（如125%、150%），tkinter获取的坐标是缩放后的逻辑坐标，而 `PIL.ImageGrab.grab()` 需要的是物理像素坐标。必须进行DPI修正。

```python
def get_screen_scale_factor() -> float:
    """获取Windows屏幕缩放比例"""
    import ctypes
    user32 = ctypes.windll.user32
    user32.SetProcessDPIAware()
    # 获取真实分辨率
    hdc = user32.GetDC(0)
    real_width = ctypes.windll.gdi32.GetDeviceCaps(hdc, 118)  # DESKTOPHORZRES
    real_height = ctypes.windll.gdi32.GetDeviceCaps(hdc, 117)  # DESKTOPVERTRES
    # 获取缩放后分辨率
    screen_width = user32.GetSystemMetrics(0)
    screen_height = user32.GetSystemMetrics(1)

    scale_x = real_width / screen_width
    scale_y = real_height / screen_height
    return scale_x  # 通常x和y缩放比例一致

# 截图时坐标转换
def logical_to_physical(x: int, y: int, scale: float) -> Tuple[int, int]:
    return int(x * scale), int(y * scale)

def physical_to_logical(x: int, y: int, scale: float) -> Tuple[int, int]:
    return int(x / scale), int(y / scale)
```

---

## 7. OCR识别模块约束

### 7.1 模型加载策略

【强制】

- 程序启动时即在后台线程初始化OCR模型
- 模型加载进度应通过托盘图标状态提示（如变色或tooltip）
- 模型加载失败时，程序仍可进入截图模式，但识别时提示"OCR引擎未就绪"

### 7.2 识别流程

【强制】

```
截图确认 → 截取选框区域 → DPI坐标转换 → 传入OCR引擎 → 提取文本 → 置信度过滤 → 格式化 → 写入剪贴板 → 系统通知
```

### 7.3 图片预处理

【强制】

- 对截图进行简单的灰度化（可选，通过配置开关控制）
- 图片尺寸超过1920×1080时，等比例压缩至该尺寸以内（保持宽高比）
- 预处理后的图片应保存在内存中，不得写入磁盘临时文件

---

## 8. 非功能需求约束

### 8.1 性能需求

【强制】

| 指标 | 要求 | 测试方法 |
|------|------|---------|
| 启动时间 | ≤ 15秒（含模型加载） | 从双击exe到托盘图标出现 |
| 截图响应时间 | ≤ 200ms（快捷键到遮罩层显示） | 从按键到遮罩层完全显示 |
| 选框绘制帧率 | ≥ 30fps（拖动时） | 视觉观察无卡顿 |
| 识别响应时间 | ≤ 3秒（1080p选区） | 从确认选框到通知弹出 |
| 内存占用 | ≤ 500MB（峰值） | 任务管理器观察 |
| CPU占用 | ≤ 30%（识别时峰值） | 任务管理器观察 |
| 安装包体积 | ≤ 200MB | 单文件exe大小 |

### 8.2 可靠性需求

【强制】

**NFR-001 异常恢复**
- 任何模块异常不得导致整个程序崩溃
- 截图模式异常时，自动关闭遮罩层并返回待机状态
- 连续异常3次后，提示用户重启程序

**NFR-002 资源泄漏防护**
- 程序运行24小时后，内存增长 ≤ 50MB
- 截图模式退出时必须正确销毁所有临时窗口和图像对象
- 不得存在未关闭的文件句柄或线程

### 8.3 可用性需求

【建议】

- 程序应提供静默安装模式（解压即用）
- 首次启动时显示简短的使用说明（可通过配置关闭）
- 日志文件按日期轮转，保留最近7天

### 8.4 可维护性需求

【强制】

**NFR-003 日志规范**
- 使用 `logging` 模块，日志级别：INFO及以上写入文件
- 日志文件路径：程序同目录下的 `logs/` 文件夹
- 日志格式：`[%(asctime)s] [%(levelname)s] [%(module)s] %(message)s`
- 单日志文件大小限制：10MB，保留3个备份

**NFR-004 代码结构**
- 采用模块化设计，每个功能模块独立文件
- 模块间通过明确的接口调用，禁止循环依赖
- 核心类必须有docstring说明

---

## 9. 代码质量约束

### 9.1 编码规范

【强制】

- 遵循 **PEP 8** 编码规范
- 行长度限制：100字符（非80字符，适应现代显示器）
- 缩进：4个空格
- 字符串引号：统一使用双引号
- 导入顺序：标准库 → 第三方库 → 本地模块，每组之间空一行

### 9.2 类型注解

【强制】

- 所有函数参数和返回值必须添加类型注解
- 复杂数据结构使用 `typing` 模块定义
- 示例：

```python
from typing import Optional, Tuple, List
from PIL import Image

def recognize_image(image: Image.Image, lang: str = "ch") -> Tuple[str, float]:
    """
    识别图片中的文字。

    Args:
        image: PIL Image对象
        lang: 识别语言代码

    Returns:
        Tuple[识别文本, 平均置信度]
    """
    ...
```

### 9.3 错误处理

【强制】

- 所有可能抛出异常的调用必须包裹在 `try-except` 块中
- 异常日志必须包含：异常类型、异常消息、堆栈跟踪
- 禁止裸 `except:`，必须捕获具体异常类型
- 用户-facing的错误必须转换为友好的中文提示

```python
# 正确示例
try:
    result = self.ocr_engine.recognize(image)
except TimeoutError as e:
    logger.error(f"OCR识别超时: {e}")
    self.show_notification("截图OCR", "识别超时，请重试")
except Exception as e:
    logger.exception(f"OCR识别未知异常: {e}")
    self.show_notification("截图OCR", "识别失败，请查看日志")
```

### 9.4 线程安全

【强制】

- OCR识别必须在独立线程中执行
- 主线程负责UI（托盘、截图遮罩层）和快捷键监听
- 截图遮罩层在独立线程中运行，避免阻塞主线程
- 线程间通信使用 `threading.Event` 和队列
- 共享状态访问必须加锁

---

## 10. 依赖管理约束

### 10.1 requirements.txt 规范

【强制】

- 所有依赖必须精确到补丁版本
- 格式：`包名==版本号`
- 必须包含 `requirements.txt` 和 `requirements-dev.txt`

```
# requirements.txt
pynput==1.7.6
Pillow==10.3.0
paddleocr==2.7.3
pyperclip==1.8.2
plyer==2.1.0
pystray==0.19.5
PyInstaller==6.7.0
```

### 10.2 模型文件管理

【强制】

- PaddleOCR模型文件必须在打包时一并包含
- 模型文件路径通过环境变量或配置指定
- 首次运行时若模型文件缺失，程序应提示用户并退出（禁止运行时自动下载）

### 10.3 离线运行保证

【强制】

- 所有依赖和模型文件必须在打包时完整包含
- 程序运行时不允许发起任何网络请求
- AI生成代码时，若涉及网络操作，必须明确标注并给出替代方案

---

## 11. 打包与部署约束

### 11.1 PyInstaller 配置

【强制】

**打包命令规范：**

```bash
pyinstaller \
    --name="ScreenOCR" \
    --onefile \
    --noconsole \
    --icon=assets/icon.ico \
    --add-data="config.json;." \
    --add-data="assets;assets" \
    --add-data="models;models" \
    --hidden-import=paddleocr \
    --hidden-import=pystray._win32 \
    --collect-all=paddleocr \
    --clean \
    main.py
```

**关键参数说明：**
- `--onefile`：单文件模式，用户只需一个exe
- `--noconsole`：隐藏控制台窗口
- `--add-data`：将配置文件、图标、模型等资源打包进exe
- `--hidden-import`：显式声明隐式导入的模块
- `--collect-all`：收集PaddleOCR的全部依赖

### 11.2 资源文件组织

【强制】

```
ScreenOCR/
├── main.py                 # 程序入口
├── config.py               # 配置管理
├── hotkey_listener.py      # 快捷键监听
├── screenshot_overlay.py   # 截图遮罩层（核心模块）
├── selection_box.py        # 矩形选框交互
├── magnifier.py            # 放大镜
├── ocr_engine.py           # OCR引擎
├── clipboard_handler.py    # 剪贴板处理
├── notifier.py             # 系统通知
├── tray_icon.py            # 系统托盘
├── utils.py                # 工具函数（含DPI处理）
├── requirements.txt
├── config.json             # 默认配置
├── assets/
│   ├── icon.ico            # 程序图标
│   ├── icon_screenshot.ico # 截图状态图标
│   ├── icon_loading.ico    # 加载状态图标
│   └── icon_error.ico      # 错误状态图标
├── models/                 # PaddleOCR模型文件
│   ├── ch_PP-OCRv4_det/
│   ├── ch_PP-OCRv4_rec/
│   └── ch_ppocr_mobile_v2.0_cls/
└── logs/                   # 日志目录（运行时创建）
```

### 11.3 运行时路径处理

【强制】

- PyInstaller打包后，资源文件路径需通过以下方式获取：

```python
import sys
import os

def get_resource_path(relative_path: str) -> str:
    """获取资源文件的绝对路径，兼容开发环境和打包环境。"""
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller打包后的临时目录
        base_path = sys._MEIPASS
    else:
        # 开发环境
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)
```

### 11.4 开机自启实现

【建议】

- 通过写入Windows注册表实现开机自启
- 注册表路径：`HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`
- 提供配置开关，用户可自主选择是否启用

---

## 12. 测试与验证约束

### 12.1 单元测试

【强制】

- 每个功能模块必须包含对应的单元测试
- 测试框架：`pytest`
- 测试覆盖率目标：≥ 80%

| 模块 | 必测场景 |
|------|---------|
| hotkey_listener | 快捷键注册、触发、释放、冲突处理 |
| screenshot_overlay | 遮罩层显示/隐藏、多显示器、DPI缩放 |
| selection_box | 选框绘制、反向拖拽、尺寸计算 |
| magnifier | 放大显示、位置调整、边界处理 |
| ocr_engine | 正常识别、空图片、倾斜文字、大分辨率 |
| config | 读取默认配置、配置项缺失、配置格式错误 |
| notifier | 正常通知、通知失败 |

### 12.2 集成测试

【强制】

- 端到端测试：快捷键 → 遮罩层 → 选框 → 确认 → 识别 → 剪贴板验证
- 并发测试：快速连续触发快捷键，验证状态切换正确
- 长时间运行测试：连续运行2小时，验证内存稳定性
- DPI测试：在125%、150%缩放比例下验证选框坐标正确

### 12.3 验收测试用例

【强制】

| 用例编号 | 场景 | 预期结果 |
|---------|------|---------|
| TC-001 | 正常截图识别 | 5秒内完成，结果正确写入剪贴板 |
| TC-002 | 快捷键触发遮罩层 | 200ms内显示全屏遮罩 |
| TC-003 | 鼠标拖拽选框 | 选框实时绘制，尺寸标签实时更新 |
| TC-004 | 放大镜功能 | 跟随鼠标，显示放大图像和RGB值 |
| TC-005 | Enter确认截图 | 退出截图模式，进入OCR识别 |
| TC-006 | Esc取消截图 | 退出截图模式，返回待机状态 |
| TC-007 | 右键取消截图 | 同TC-006 |
| TC-008 | 双击确认截图 | 同TC-005 |
| TC-009 | 选框调整手柄 | 拖拽手柄可调整选框大小 |
| TC-010 | 连续快速触发 | 不崩溃，排队执行或忽略重复触发 |
| TC-011 | 识别为空图片 | 提示"未识别到文字" |
| TC-012 | DPI缩放125% | 选框坐标与截图区域一致 |
| TC-013 | 多显示器 | 遮罩层覆盖所有屏幕，选框跨屏幕正常 |
| TC-014 | 程序重启后 | 保留用户配置，快捷键正常 |

---

## 13. 异常处理约束

### 13.1 异常分类与处理策略

【强制】

| 异常类型 | 场景 | 处理策略 |
|---------|------|---------|
| 截图模式异常 | 遮罩层创建失败、窗体显示异常 | 关闭遮罩层，记录日志，返回待机状态 |
| 选框异常 | 选框尺寸为0、坐标越界 | 提示"请重新选择区域"，保持截图模式 |
| OCR初始化异常 | 模型文件缺失、内存不足 | 弹出错误通知，程序优雅退出 |
| 识别异常 | 图片损坏、模型推理错误 | 提示"识别失败"，恢复到待机状态 |
| 快捷键异常 | 快捷键被占用、权限不足 | 尝试备用快捷键，提示用户 |
| 通知异常 | 通知服务不可用 | 静默失败，不影响主流程 |
| 配置异常 | 配置文件损坏、格式错误 | 重置为默认配置，提示用户 |

### 13.2 日志记录规范

【强制】

- 所有异常必须记录完整堆栈跟踪
- 用户操作（快捷键触发、截图确认、识别完成）记录INFO级别
- 异常和错误记录ERROR级别
- 调试信息记录DEBUG级别（仅开发环境启用）

---

## 14. 版本管理与迭代约束

### 14.1 版本号规范

【强制】

采用语义化版本控制（SemVer）：`主版本号.次版本号.修订号`

| 版本变化 | 触发条件 |
|---------|---------|
| 主版本号+1 | 不兼容的API或配置变更 |
| 次版本号+1 | 新增功能，向后兼容 |
| 修订号+1 | Bug修复，向后兼容 |

### 14.2 迭代流程

【建议】

```
迭代规划 → AI生成代码 → 人工审查 → 单元测试 → 集成测试 → Bug修复 → 版本发布
```

- 每个迭代周期不超过1周
- 每次迭代必须有明确的交付物和验收标准
- 版本发布前必须通过全部测试用例

---

## 15. 安全与隐私约束

### 15.1 数据安全

【强制】

- 截图过程中涉及的屏幕数据仅在内存中处理，不得写入磁盘
- 识别结果仅写入剪贴板，不得上传至任何服务器
- 日志中不得记录截图内容或识别结果（可记录字符数）

### 15.2 权限最小化

【强制】

- 程序运行不需要管理员权限（除非用户启用开机自启）
- 不得请求不必要的系统权限
- 不得修改系统关键配置（注册表操作仅限自启项）

### 15.3 第三方库安全

【强制】

- 所有第三方库必须通过 `pip audit` 或 `safety check` 进行漏洞扫描
- 禁止使用存在已知高危CVE的库版本
- 模型文件来源必须可信（官方PaddleOCR仓库）

---

## 16. 验收标准

### 16.1 功能验收

【强制】

| 验收项 | 通过标准 |
|--------|---------|
| 核心流程 | 快捷键→遮罩层→选框→确认→识别→粘贴，全流程可复现 |
| 截图交互 | 遮罩层显示正常，选框绘制流畅，放大镜功能完整 |
| 异常处理 | 全部异常场景有友好提示，程序不崩溃 |
| 配置管理 | 配置文件读写正常，默认值合理 |
| 托盘功能 | 菜单全部可用，图标状态正确 |

### 16.2 性能验收

【强制】

| 验收项 | 通过标准 |
|--------|---------|
| 启动时间 | ≤ 15秒（含模型加载） |
| 截图响应 | 快捷键到遮罩层 ≤ 200ms |
| 选框帧率 | 拖动时 ≥ 30fps |
| 识别速度 | 1080p选区 ≤ 3秒 |
| 内存占用 | ≤ 500MB |
| 长时间运行 | 2小时无内存泄漏 |

### 16.3 打包验收

【强制】

| 验收项 | 通过标准 |
|--------|---------|
| 单文件 | 仅一个exe，无额外依赖文件 |
| 离线运行 | 断网环境下功能完整 |
| 兼容性 | Windows 10/11 均可运行 |
| 体积 | ≤ 200MB |

---

## 17. 附录

### 附录A：术语表

| 术语 | 说明 |
|------|------|
| OCR | Optical Character Recognition，光学字符识别 |
| PIL | Python Imaging Library，Python图像处理库 |
| DPI | Dots Per Inch，此处指Windows显示缩放比例 |
| Toast | Windows系统通知弹窗 |
| 剪贴板 | Clipboard，系统级数据暂存区 |
| 托盘 | System Tray，Windows任务栏右侧图标区 |
| PyInstaller | Python程序打包工具 |
| PaddleOCR | 百度开源的OCR引擎 |
| tkinter | Python标准GUI库 |
| 遮罩层 | Overlay，截图时的半透明覆盖层 |
| 选框 | Selection Box，用户拖拽选择的矩形区域 |
| 放大镜 | Magnifier，光标处的局部放大显示 |

### 附录B：配置文件示例

```json
{
    "screenshot_hotkey": "<alt>+a",
    "lang": "ch",
    "use_gpu": false,
    "confidence_threshold": 0.5,
    "recognition_timeout": 5,
    "auto_start": false,
    "magnifier_size": 120,
    "magnifier_scale": 2,
    "selection_border_color": "#0096FF",
    "mask_alpha": 0.3
}
```

### 附录C：AI开发检查清单

AI在每次生成代码或提供方案前，必须逐项确认：

- [ ] 是否遵循了本文档的技术栈约束？
- [ ] 是否包含了完整的异常处理？
- [ ] 是否避免了硬编码路径？
- [ ] 是否考虑了PyInstaller打包后的路径问题？
- [ ] 是否处理了Windows DPI缩放问题？
- [ ] 是否确保了离线运行能力？
- [ ] 是否添加了必要的类型注解？
- [ ] 是否遵循了PEP 8编码规范？
- [ ] 是否提供了可验证的测试用例？
- [ ] 是否避免了需要管理员权限的操作？
- [ ] 是否确保了资源正确释放？
- [ ] 截图遮罩层是否独立线程运行？
- [ ] 是否包含放大镜和实时尺寸显示功能？
- [ ] 是否支持Enter确认和Esc取消？

### 附录D：参考文档

- [PEP 8 – Style Guide for Python Code](https://peps.python.org/pep-0008/)
- [PyInstaller Documentation](https://pyinstaller.org/en/stable/)
- [PaddleOCR GitHub](https://github.com/PaddlePaddle/PaddleOCR)
- [pynput Documentation](https://pynput.readthedocs.io/)
- [tkinter Documentation](https://docs.python.org/3/library/tkinter.html)
- [微信桌面版截图功能说明](https://www.bandicam.cn/how-to-screen-capture/)
- [Snipaste 更新日志 - 放大镜功能参考](https://github.com/Snipaste/feedback/wiki/更新日志)

---

> **文档维护说明：** 本文档由项目管理者维护，AI开发助手在参与项目前必须确认已阅读并理解本文档全部内容。任何对本文档的修改必须经过版本控制并通知所有相关人员。
