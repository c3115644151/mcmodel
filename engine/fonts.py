"""标注字体：预览图上的文字不能假设某一个系统字体存在。

PIL 的 ImageFont.truetype("arial.ttf") 在 Linux 的 CI 上直接抛 OSError，而 Windows 字体
目录也不是每台机器都在 C: 盘同一个位置。按候选表找一个能用的；都找不到就退到 PIL 自带的
位图字体，图照样出得来，只是字丑。
"""
from __future__ import annotations

import os
from pathlib import Path

from PIL import ImageFont

CANDIDATES = (
    os.environ.get("DWELLING_FONT", ""),
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
)


def label_font(size: int):
    for candidate in CANDIDATES:
        if candidate and Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)
