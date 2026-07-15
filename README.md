# 截图OCR工具

轻量级 Windows 桌面截图 OCR 工具，支持"截图→快捷键→识别→粘贴"的极简工作流。

## 功能简介

使用系统截图工具（Win+Shift+S）截取屏幕区域后，按下全局快捷键（默认 Alt+V），程序自动识别剪贴板图片中的文字并写回剪贴板，直接 Ctrl+V 即可粘贴使用。

## 系统要求

- Windows 10/11（64 位）
- 内存 ≥ 4GB
- 磁盘空间 ≥ 2GB（EasyOCR 模型约 2GB）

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

1. 按 **Win+Shift+S** 截取屏幕文字区域
2. 按 **Alt+V** 触发 OCR 识别
3. 看到通知「文字已复制到剪贴板」后
4. **Ctrl+V** 粘贴文字

## 配置文件

程序首次启动时自动在同目录生成 `config.json`，可编辑以下配置项：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `hotkey` | `"<alt>+v"` | 全局快捷键组合（pynput 格式） |
| `lang` | `"ch"` | OCR 识别语言（ch=简体中文+英文, en=仅英文） |
| `use_gpu` | `false` | 是否使用 GPU 加速 |
| `preprocess_gray` | `false` | 是否启用灰度预处理 |
| `max_image_size` | `[1920, 1080]` | 图片最大尺寸限制 |
| `confidence_threshold` | `0.5` | 识别置信度阈值（0~1） |
| `recognition_timeout` | `5` | 识别超时时间（秒） |
| `auto_start` | `false` | 是否开机自启 |

## 常见问题

**Q: 快捷键无响应？**
A: 检查是否被其他程序占用。程序会自动尝试备用快捷键并弹出通知。

**Q: 首次启动很慢？**
A: EasyOCR 首次运行需要下载模型文件（约 2GB），请耐心等待。后续启动会直接使用本地缓存的模型。

**Q: 启动后只看到托盘图标？**
A: 符合预期——程序最小化到系统托盘。右键托盘图标可进行手动识别、暂停快捷键、打开设置或退出。

**Q: 识别准确度不够？**
A: 确保截图文字清晰、背景简洁。可调整 `config.json` 中的 `confidence_threshold`（降低阈值保留更多结果）。

## 托盘图标说明

| 图标颜色 | 状态 |
|---------|------|
| 蓝色 | 正常待机 |
| 橙色 | 识别进行中 |
| 红色 | 异常 |

## 日志位置

日志文件位于程序同目录下的 `logs/` 文件夹，按日期轮转保留。

## 技术栈

- **Python** 3.10+
- **OCR 引擎**：EasyOCR（离线运行，中英文支持好）
- **快捷键**：pynput
- **剪贴板**：Pillow + pyperclip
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
├── clipboard_handler.py    # 剪贴板处理
├── ocr_engine.py           # OCR引擎
├── notifier.py             # 系统通知
├── tray_icon.py            # 系统托盘
├── utils.py                # 工具函数
├── requirements.txt        # 生产依赖
├── requirements-dev.txt    # 开发依赖
├── assets/                 # 图标资源
├── tests/                  # 单元测试
└── logs/                   # 日志目录（运行时创建）
```
