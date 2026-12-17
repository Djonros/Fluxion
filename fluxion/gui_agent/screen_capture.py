"""Быстрый захват экрана в память: mss → downscale → JPEG → base64.

Производительность (Windows 10/11, один монитор 1920×1080): захват 15–30 мс,
downscale + JPEG 20–40 мс — суммарно <100 мс. Ничего не пишется на диск:
результат живёт в ``bytes``/``str`` и передаётся в VLM строкой.
"""
from __future__ import annotations

import base64
import dataclasses
import io
import threading
import time
from dataclasses import dataclass

import mss
from PIL import Image

#: монитор по умолчанию: первичный, в физических пикселях
MAX_WIDTH = 1280          # VLM не нужен 4K: меньше пикселей — быстрее ответ
JPEG_QUALITY = 70         # текст в интерфейсах читается и на 70
_CAPTURE_TIMEOUT_S = 5.0

# mss требует свой экземпляр на поток (дескрипторы DC не разделяются)
_local = threading.local()


def _mss() -> mss.mss:
    """Экземпляр mss для текущего потока (лениво)."""
    inst = getattr(_local, "mss", None)
    if inst is None:
        inst = mss.mss()
        _local.mss = inst
    return inst


@dataclass(frozen=True)
class Screenshot:
    """Один кадр экрана, готовый к отправке в VLM.

    ``scale`` — во сколько раз изображение меньше экрана: координаты,
    названные VLM в пикселях изображения, делятся на него при клике.
    """

    jpeg: bytes          # сжатый кадр
    data_url: str        # "data:image/jpeg;base64,…" для vision-запроса
    width: int           # размер ПОСЛЕ downscale (пиксели изображения)
    height: int
    scale: float         # screen_px / image_px, >= 1.0
    took_ms: float       # сколько занял захват+сжатие

    @classmethod
    def from_image(cls, image: Image.Image, scale: float, took_ms: float,
                   quality: int = JPEG_QUALITY) -> "Screenshot":
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=quality, optimize=False)
        jpeg = buffer.getvalue()
        return cls(
            jpeg=jpeg,
            data_url="data:image/jpeg;base64," + base64.b64encode(jpeg).decode("ascii"),
            width=image.width,
            height=image.height,
            scale=scale,
            took_ms=took_ms,
        )


def _monitor_rect(region: tuple[int, int, int, int] | None) -> dict:
    """region (left, top, width, height) → словарь для mss; None — весь первичный монитор."""
    if region is None:
        return _mss().monitors[1]
    left, top, width, height = region
    return {"left": int(left), "top": int(top), "width": int(width), "height": int(height)}


def capture(region: tuple[int, int, int, int] | None = None,
            max_width: int = MAX_WIDTH,
            quality: int = JPEG_QUALITY) -> Screenshot:
    """Захватить экран (или *region* left/top/width/height) и сжать в JPEG.

    Всё в памяти; исключение mss (например, заблокированная сессия) уходит
    вызывающему — агент_loop превратит его в событие ошибки, не в краш.
    """
    started = time.perf_counter()
    with mss.mss() as sct:
        raw = sct.grab(_monitor_rect(region))
    image = Image.frombytes("RGB", raw.size, raw.rgb)

    scale = 1.0
    if image.width > max_width:
        scale = image.width / max_width
        # целочисленный reduce быстрее классического resize (2–3× на 4K);
        # остаток догоняем точным resize до max_width
        factor = max(1, int(scale))
        if factor > 1:
            image = image.reduce(factor)
            scale = raw.size[0] / image.width
        if image.width > max_width:
            image = image.resize((max_width, round(image.height * max_width / image.width)),
                                 Image.BILINEAR)

    took_ms = (time.perf_counter() - started) * 1000.0
    return Screenshot.from_image(image, scale, took_ms, quality=quality)


def screen_size() -> tuple[int, int]:
    """Размер первичного монитора в пикселях экрана (не изображения)."""
    mon = _mss().monitors[1]
    return int(mon["width"]), int(mon["height"])


__all__ = ["MAX_WIDTH", "JPEG_QUALITY", "Screenshot", "capture", "screen_size"]
