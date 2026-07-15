# 截图OCR工具

轻量级 Windows 桌面截图 OCR 工具，内置区域截图功能，按 Alt+A → 拖拽选框 → 确认 → 自动识别 → Ctrl+V 粘贴，交互体验对标微信桌面版截图。

## 功能简介

按下全局快捷键（默认 **Alt+A**），程序进入截图模式：全屏显示半透明遮罩层，鼠标拖拽选择截图区域（支持放大镜、实时尺寸显示、选框调整），Enter/双击确认后自动进行 OCR 文字识别，结果写入剪贴板，直接 Ctrl+V 即可粘贴。

## 系统要求

- Windows 10/11（64 位）
- 内存 ≥ 4GB
- 磁盘空间 ≥ 2GB（OCR 模型约 2GB）

## 安装方法

### 方式一：从源码运行（推荐）

```bash
# 1. 创建虚拟环境
python -m venv venv
venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 生成图标
python generate_icons.py

# 4. 启动程序
python main.py
```

### 方式二：自行打包为 exe

```bash
pip install -r requirements.txt
python generate_icons.py

pyinstaller ^
    --name="ScreenOCR" ^
    --onefile ^
    --noconsole ^
    --icon=assets/icon.ico ^
    --add-data="config.json;." ^
    --add-data="assets;assets" ^
    --hidden-import=easyocr ^
    --hidden-import=pystray._win32 ^
    --collect-all=easyocr ^
    --clean ^
    main.py
```

## 使用方法

1. 按 **Alt+A** 进入截图模式
2. 鼠标拖拽选择文字区域（支持放大镜定位）
3. 按 **Enter** 或**双击**确认截图（Esc 或右键取消）
4. 看到通知「文字已复制到剪贴板」后
5. **Ctrl+V** 粘贴文字

## 截图交互说明

| 操作 | 说明 |
|------|------|
| 鼠标左键拖拽 | 绘制矩形选框 |
| 选框左上角 | 实时显示尺寸（宽×高 px） |
| 放大镜 | 光标处 2× 放大，显示十字准星和 RGB 色值 |
| 8 方向手柄 | 拖拽调整选框大小 |
| Enter / 双击 | 确认截图，进入 OCR 识别 |
| Esc / 右键 | 取消截图，返回待机 |

## 配置文件

程序首次启动时自动在同目录生成 `config.json`，可编辑以下配置项：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `screenshot_hotkey` | `"<alt>+a"` | 全局快捷键组合（pynput 格式） |
| `lang` | `"ch"` | OCR 识别语言（ch=简体中文+英文, en=仅英文） |
| `use_gpu` | `false` | 是否使用 GPU 加速 |
| `confidence_threshold` | `0.5` | 识别置信度阈值（0~1） |
| `recognition_timeout` | `5` | 识别超时时间（秒） |
| `auto_start` | `false` | 是否开机自启 |
| `magnifier_size` | `120` | 放大镜尺寸（像素） |
| `magnifier_scale` | `2` | 放大镜放大倍数 |
| `selection_border_color` | `"#0096FF"` | 选框边框颜色 |
| `mask_alpha` | `0.3` | 遮罩层透明度（0~1） |

## 常见问题

**Q: 快捷键无响应？**
A: 检查是否被其他程序占用。程序会自动尝试备用快捷键并弹出通知。

**Q: 首次启动很慢？**
A: OCR 引擎首次运行需要下载模型文件（约 2GB），请耐心等待。后续启动会直接使用本地缓存的模型。

**Q: 启动后只看到托盘图标？**
A: 符合预期——程序最小化到系统托盘。右键托盘图标可进行手动截图识别、暂停快捷键、打开设置或退出。

**Q: 识别准确度不够？**
A: 确保截图文字清晰、背景简洁。可调整 `config.json` 中的 `confidence_threshold`（降低阈值保留更多结果）。

## 托盘图标说明

| 图标颜色 | 状态 |
|---------|------|
| 蓝色 | 正常待机 |
| 青色 | 截图模式 |
| 橙色 | 识别进行中 |
| 红色 | 异常 |

## 日志位置

日志文件位于程序同目录下的 `logs/` 文件夹，按日期轮转保留。

## 技术栈

- **Python** 3.10+
- **OCR 引擎**：EasyOCR（离线运行，中英文支持好）
- **截图**：Pillow ImageGrab + tkinter 遮罩层
- **快捷键**：pynput
- **剪贴板**：pyperclip
- **通知**：plyer（Windows Toast）
- **托盘**：pystray
- **打包**：PyInstaller

## 项目结构

```
ScreenOCR/
├── main.py                 # 程序入口
├── config.py               # 配置管理
├── config.json             # 默认配置
├── hotkey_listener.py      # 快捷键监听
├── screenshot_overlay.py   # 截图遮罩层（核心）
├── selection_box.py        # 矩形选框交互
├── magnifier.py            # 放大镜
├── clipboard_handler.py    # 剪贴板处理
├── ocr_engine.py           # OCR 引擎
├── notifier.py             # 系统通知
├── tray_icon.py            # 系统托盘
├── utils.py                # 工具函数（含 DPI 处理）
├── generate_icons.py       # 图标生成器
├── requirements.txt        # 生产依赖
├── requirements-dev.txt    # 开发依赖
├── assets/                 # 图标资源
│   ├── icon.ico            # 正常状态
│   ├── icon_screenshot.ico # 截图状态
│   ├── icon_loading.ico    # 加载状态
│   └── icon_error.ico      # 错误状态
├── tests/                  # 单元测试
└── logs/                   # 日志目录（运行时创建）
```
