from io import BytesIO

from PIL import Image

ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
THUMB_LONG_EDGE = 240
MEDIUM_LONG_EDGE = 1080


def verify_and_read_size(data: bytes) -> tuple[int, int, str]:
    """用 Pillow 实际打开一次，防伪装文件。返回 (width, height, format_lower)。"""
    with Image.open(BytesIO(data)) as img:
        img.verify()
    with Image.open(BytesIO(data)) as img:
        return img.width, img.height, (img.format or "").lower()


def make_resized(data: bytes, long_edge: int) -> bytes:
    """等比缩放到长边 long_edge，输出 JPEG。"""
    with Image.open(BytesIO(data)) as img:
        img = img.convert("RGB")
        w, h = img.size
        if max(w, h) > long_edge:
            if w >= h:
                img = img.resize((long_edge, round(h * long_edge / w)), Image.LANCZOS)
            else:
                img = img.resize((round(w * long_edge / h), long_edge), Image.LANCZOS)
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=88)
        return buf.getvalue()
