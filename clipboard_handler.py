# -*- coding: utf-8 -*-
"""剪贴板处理模块。

负责从系统剪贴板读取图片/文本、判断内容类型、图片预处理、
以及将识别结果写回剪贴板。所有剪贴板操作均包含完整的异常处理。
"""

import logging
import time
from typing import Optional, Tuple

from PIL import Image, ImageGrab

logger = logging.getLogger(__name__)


class ClipboardHandler:
    """系统剪贴板读写封装。

    Attributes:
        max_image_size: 图片最大尺寸（宽, 高），超出时等比缩放。
        preprocess_gray: 是否启用灰度预处理。
        retry_count: 写剪贴板重试次数。
        retry_interval: 重试间隔（秒）。
    """

    def __init__(
        self,
        max_image_size: Tuple[int, int] = (1920, 1080),
        preprocess_gray: bool = False,
        retry_count: int = 3,
        retry_interval: float = 0.5,
    ) -> None:
        """初始化剪贴板处理器。

        Args:
            max_image_size: 图片最大尺寸（宽, 高）。
            preprocess_gray: 是否对图片进行灰度化预处理。
            retry_count: 写操作重试次数。
            retry_interval: 重试间隔（秒）。
        """
        self.max_image_size: Tuple[int, int] = max_image_size
        self.preprocess_gray: bool = preprocess_gray
        self.retry_count: int = retry_count
        self.retry_interval: float = retry_interval

    # ------------------------------------------------------------------
    # 公开 API
    # ------------------------------------------------------------------

    def get_image(self) -> Optional[Image.Image]:
        """从剪贴板读取图片。

        Returns:
            PIL Image 对象（RGB 模式）；若剪贴板不含图片则返回 None。
        """
        try:
            img = ImageGrab.grabclipboard()
        except Exception as exc:
            logger.error("读取剪贴板图片异常: %s", exc, exc_info=True)
            return None

        if img is None:
            return None

        if not isinstance(img, Image.Image):
            # 可能获取到文件路径列表或其他非 Image 对象
            return None

        # 统一转换为 RGB 模式
        if img.mode != "RGB":
            try:
                img = img.convert("RGB")
            except Exception as exc:
                logger.error("图片格式转换失败（mode=%s）: %s", img.mode, exc)
                return None

        return img

    def get_text(self) -> Optional[str]:
        """从剪贴板读取文本内容。

        Returns:
            剪贴板中的文本；若剪贴板不含文本或读取失败则返回 None。
        """
        try:
            import pyperclip  # type: ignore[import-untyped]

            text: str = pyperclip.paste()
            if text and isinstance(text, str) and text.strip():
                return text
            return None
        except Exception as exc:
            logger.error("读取剪贴板文本异常: %s", exc, exc_info=True)
            return None

    def copy_text(self, text: str) -> bool:
        """将文本写入剪贴板，失败时最多重试 retry_count 次。

        Args:
            text: 要写入的文本内容。

        Returns:
            True 表示写入成功，False 表示全部重试失败。
        """
        for attempt in range(1, self.retry_count + 1):
            try:
                import pyperclip  # type: ignore[import-untyped]

                pyperclip.copy(text)
                logger.debug("文本已写入剪贴板（第 %d 次尝试）", attempt)
                return True
            except Exception as exc:
                logger.warning(
                    "剪贴板写入失败（第 %d/%d 次）: %s",
                    attempt,
                    self.retry_count,
                    exc,
                )
                if attempt < self.retry_count:
                    time.sleep(self.retry_interval)

        logger.error("剪贴板写入彻底失败（已重试 %d 次）", self.retry_count)
        return False

    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """对图片进行预处理：尺寸压缩 + 可选灰度化。

        所有处理在内存中完成，不产生临时文件。

        Args:
            image: 原始 PIL Image 对象。

        Returns:
            预处理后的 PIL Image 对象。
        """
        width, height = image.size
        max_w, max_h = self.max_image_size

        # 尺寸等比压缩
        if width > max_w or height > max_h:
            ratio = min(max_w / width, max_h / height)
            new_size = (int(width * ratio), int(height * ratio))
            try:
                image = image.resize(new_size, Image.Resampling.LANCZOS)
                logger.debug("图片已缩放：%dx%d → %dx%d", width, height, *new_size)
            except Exception as exc:
                logger.warning("图片缩放失败，使用原始尺寸: %s", exc)

        # 可选灰度化
        if self.preprocess_gray:
            try:
                image = image.convert("L").convert("RGB")
                logger.debug("图片已灰度化")
            except Exception as exc:
                logger.warning("灰度化失败，使用原始图片: %s", exc)

        return image

    def get_content_type(self) -> str:
        """判断当前剪贴板内容类型。

        Returns:
            "image" | "text" | "empty"
        """
        img = self.get_image()
        if img is not None:
            return "image"
        text = self.get_text()
        if text is not None:
            return "text"
        return "empty"
