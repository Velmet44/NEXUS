from __future__ import annotations

import base64
from io import BytesIO

import mss
from PIL import Image


def capture_region_to_base64(x: int, y: int, width: int, height: int, quality: int = 80) -> str:
    region = {
        "left": max(0, int(x)),
        "top": max(0, int(y)),
        "width": max(1, int(width)),
        "height": max(1, int(height)),
    }
    with mss.mss() as sct:
        shot = sct.grab(region)
    image = Image.frombuffer("RGB", shot.size, shot.bgra, "raw", "BGRX")
    image.thumbnail((1600, 1600))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=quality, optimize=True)
    return base64.b64encode(buffer.getvalue()).decode("ascii")
