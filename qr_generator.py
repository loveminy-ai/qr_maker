"""QR 생성 및 로고 합성."""

from __future__ import annotations

import io
import re
import zipfile
from urllib.parse import urlparse

import qrcode
from PIL import Image, ImageDraw
from qrcode.constants import ERROR_CORRECT_H

DEFAULT_LOGO_RATIO = 0.22
MAX_LOGO_RATIO = 0.25


def parse_urls(text: str) -> list[str]:
    """줄 단위 URL을 파싱하고 중복·공백을 제거한다."""
    seen: set[str] = set()
    urls: list[str] = []
    for raw in text.splitlines():
        url = raw.strip()
        if not url or url in seen:
            continue
        seen.add(url)
        urls.append(url)
    return urls


def filename_for(index: int, url: str) -> str:
    """001_example.com.png 형식의 안전한 파일명을 만든다."""
    candidate = url if "://" in url else f"https://{url}"
    parsed = urlparse(candidate)
    host = parsed.netloc or parsed.path or "qr"
    host = host.removeprefix("www.")
    host = re.sub(r"[^\w.-]", "_", host).strip("._") or "qr"
    return f"{index:03d}_{host}.png"


def _rounded_white_bg(size: tuple[int, int], radius: int) -> Image.Image:
    bg = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(bg)
    draw.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=(255, 255, 255, 255))
    return bg


def make_qr(
    url: str,
    logo: Image.Image | None = None,
    *,
    box_size: int = 12,
    border: int = 4,
    logo_ratio: float = DEFAULT_LOGO_RATIO,
    fill_color: str = "#111111",
    back_color: str = "#FFFFFF",
) -> Image.Image:
    """URL QR을 만들고, 있으면 가운데에 로고를 합성한다."""
    logo_ratio = min(max(logo_ratio, 0.10), MAX_LOGO_RATIO)

    qr = qrcode.QRCode(
        error_correction=ERROR_CORRECT_H,
        box_size=box_size,
        border=border,
    )
    qr.add_data(url.strip())
    qr.make(fit=True)
    img = qr.make_image(fill_color=fill_color, back_color=back_color).convert("RGBA")

    if logo is None:
        return img

    qr_w, qr_h = img.size
    logo_size = int(min(qr_w, qr_h) * logo_ratio)
    overlay = logo.convert("RGBA")
    overlay.thumbnail((logo_size, logo_size), Image.Resampling.LANCZOS)

    pad = max(8, logo_size // 10)
    bg_size = (overlay.size[0] + pad * 2, overlay.size[1] + pad * 2)
    radius = max(10, min(bg_size) // 5)
    bg = _rounded_white_bg(bg_size, radius)
    bg.paste(overlay, (pad, pad), overlay)

    pos = ((qr_w - bg.size[0]) // 2, (qr_h - bg.size[1]) // 2)
    img.paste(bg, pos, bg)
    return img


def images_to_zip(items: list[tuple[str, Image.Image]]) -> bytes:
    """(파일명, 이미지) 목록을 PNG ZIP 바이트로 묶는다."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, image in items:
            png = io.BytesIO()
            image.convert("RGB").save(png, format="PNG")
            zf.writestr(name, png.getvalue())
    return buffer.getvalue()


def image_to_png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="PNG")
    return buffer.getvalue()
