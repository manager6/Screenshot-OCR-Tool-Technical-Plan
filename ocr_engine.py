# -*- coding: utf-8 -*-
"""OCR 文字识别引擎模块。

封装 EasyOCR 引擎，提供线程安全的懒加载初始化及带超时控制的识别接口。
识别结果按置信度阈值过滤，按阅读顺序拼接，自动去除首尾空白。

注意：原设计文档指定 PaddleOCR，但当前环境 Python 3.14 无 PaddlePaddle
wheel，因此适配为 EasyOCR。EasyOCR 同样支持离线运行（模型首次下载后可
离线使用），中英文识别精度良好。
"""

import logging
import threading
from typing import Any, List, Optional, Tuple

from PIL import Image

from config import ConfigManager

logger = logging.getLogger(__name__)

# EasyOCR 返回类型：List[ (bbox, text, confidence), ... ]
_OcrResultEntry = Tuple[Any, str, float]


class OCREngine:
    """EasyOCR 引擎封装。

    线程安全的懒加载：首次调用 recognize() 时自动触发模型初始化，
    后续调用复用同一实例。初始化通过内部锁保证只执行一次。

    Attributes:
        lang: OCR 识别语言列表。
        use_gpu: 是否使用 GPU 加速。
        config: 配置管理器引用，用于读取置信度阈值。
    """

    LANG_MAP = {
        "ch": ["ch_sim", "en"],
        "en": ["en"],
        "ch_tra": ["ch_tra", "en"],
    }

    def __init__(
        self,
        config: ConfigManager,
        lang: str = "ch",
        use_gpu: bool = False,
    ) -> None:
        """初始化 OCR 引擎。

        Args:
            config: ConfigManager 实例，用于获取 confidence_threshold。
            lang: 识别语言代码（默认 ch -> ch_sim + en）。
            use_gpu: 是否启用 GPU（默认 False）。
        """
        self.lang: str = lang
        self.use_gpu: bool = use_gpu
        self.config: ConfigManager = config
        self._ocr: Any = None
        self._init_lock = threading.Lock()
        self._initialized: bool = False

    # ------------------------------------------------------------------
    # 公开 API
    # ------------------------------------------------------------------

    def initialize(self) -> None:
        """显式触发模型初始化（阻塞调用）。

        若已初始化则立即返回。通常在程序启动时的后台线程中调用。

        Raises:
            RuntimeError: 引擎初始化失败时抛出。
        """
        with self._init_lock:
            if self._initialized:
                return
            try:
                import easyocr  # type: ignore[import-untyped]

                lang_list = self.LANG_MAP.get(self.lang, ["ch_sim", "en"])
                self._ocr = easyocr.Reader(
                    lang_list=lang_list,
                    gpu=self.use_gpu,
                    verbose=False,
                )
                self._initialized = True
                logger.info(
                    "OCR 引擎初始化完成（lang=%s, gpu=%s）",
                    self.lang,
                    self.use_gpu,
                )
            except Exception as exc:
                logger.error("OCR 模型初始化失败: %s", exc, exc_info=True)
                raise RuntimeError(f"OCR 模型初始化失败: {exc}") from exc

    def recognize(
        self,
        image: Image.Image,
        timeout: float = 5.0,
    ) -> Tuple[str, float]:
        """识别图片中的文字。

        若引擎尚未初始化，自动触发初始化。识别在独立线程中执行以支持超时控制。

        Args:
            image: PIL Image 对象（RGB 模式）。
            timeout: 单次识别超时时间（秒），默认 5 秒。

        Returns:
            (识别文本, 平均置信度)，文本按阅读顺序排列。

        Raises:
            RuntimeError: 引擎初始化失败时抛出。
            TimeoutError: 识别超时时抛出。
        """
        if not self._initialized:
            self.initialize()

        result_container: List[Tuple[str, float]] = []
        error_container: List[Exception] = []

        def _run() -> None:
            try:
                text, confidence = self._do_recognize(image)
                result_container.append((text, confidence))
            except Exception as exc:
                error_container.append(exc)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
        thread.join(timeout=timeout)

        if thread.is_alive():
            logger.error("OCR 识别超时（%s 秒）", timeout)
            raise TimeoutError(f"OCR 识别超时（{timeout} 秒）")

        if error_container:
            raise error_container[0]

        if result_container:
            return result_container[0]

        return ("", 0.0)

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------

    def _do_recognize(self, image: Image.Image) -> Tuple[str, float]:
        """执行 OCR 识别并处理结果。

        Args:
            image: PIL Image 对象。

        Returns:
            (拼接文本, 平均置信度)。
        """
        threshold: float = self.config.get("confidence_threshold") or 0.5

        # EasyOCR.ocr() 接受 PIL Image，返回 numpy 数组
        import numpy as np
        img_array: Any = np.array(image)

        raw_results: List[_OcrResultEntry] = self._ocr.readtext(img_array)

        if raw_results is None or len(raw_results) == 0:
            logger.info("OCR 识别结果为空")
            return ("", 0.0)

        # 按置信度过滤并按位置排序（y 坐标为主、x 坐标为辅）
        detected: List[Tuple[float, float, str]] = []
        for bbox, text, confidence in raw_results:
            if confidence >= threshold:
                y_center = (bbox[0][1] + bbox[2][1]) / 2.0
                detected.append((y_center, bbox[0][0], text))

        if not detected:
            logger.info("经置信度过滤后无有效文字（阈值=%s）", threshold)
            return ("", 0.0)

        # 按阅读顺序排序：从上到下（行分组）、从左到右
        detected.sort(key=lambda item: (round(item[0] / 10) * 10, item[1]))

        lines: List[str] = [text for _, _, text in detected]

        # 合并连续空行为单个空行，去除首尾空白行
        cleaned: List[str] = []
        prev_blank = False
        for line in lines:
            stripped = line.strip()
            if stripped == "":
                if not prev_blank and cleaned:
                    cleaned.append("")
                prev_blank = True
            else:
                cleaned.append(stripped)
                prev_blank = False

        while cleaned and cleaned[-1] == "":
            cleaned.pop()

        text = "\n".join(cleaned)

        # 平均置信度
        avg_conf = sum(itm[2] for itm in raw_results if itm[2] >= threshold)
        avg_conf = avg_conf / max(len(detected), 1)

        logger.info("OCR 识别完成：共 %d 字符", len(text))
        return (text, avg_conf)
