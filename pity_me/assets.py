from __future__ import annotations

import hashlib
import re
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

from .models import BannerType


class AssetManager:
    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get_portrait(self, item_name: str, banner_type: BannerType) -> Path:
        slug = slugify(item_name)
        filename = f"{banner_type.value}_{slug}.png"
        target = self.cache_dir / filename
        if target.exists():
            return target
        downloaded = self._download_portrait(target, slug, banner_type, item_name)
        if downloaded:
            return target
        self._generate_fallback(target, item_name)
        return target

    def _download_portrait(
        self, target: Path, slug: str, banner_type: BannerType, item_name: str
    ) -> bool:
        base = "https://api.genshin.dev"
        try:
            if banner_type == BannerType.CHARACTER:
                fandom_url = _fandom_portrait_url(item_name)
                if fandom_url:
                    response = requests.get(fandom_url, timeout=10)
                    if response.status_code == 200 and response.content:
                        target.write_bytes(response.content)
                        return True
                url = f"{base}/characters/{slug}/icon"
            else:
                fandom_url = _fandom_weapon_icon_url(item_name)
                if fandom_url:
                    response = requests.get(fandom_url, timeout=10)
                    if response.status_code == 200 and response.content:
                        target.write_bytes(response.content)
                        return True
                url = f"{base}/weapons/{slug}/icon"
            response = requests.get(url, timeout=10)
            if response.status_code == 200 and response.content:
                target.write_bytes(response.content)
                return True
            return False
        except requests.RequestException:
            return False

    def _generate_fallback(self, target: Path, item_name: str) -> None:
        size = 256
        img = Image.new("RGB", (size, size), color="#111827")
        draw = ImageDraw.Draw(img)
        draw.rectangle([8, 8, size - 8, size - 8], outline="#f59e0b", width=4)
        font = ImageFont.load_default()
        text = item_name[:12]
        text_box = draw.textbbox((0, 0), text, font=font)
        text_w, text_h = text_box[2] - text_box[0], text_box[3] - text_box[1]
        draw.text(
            ((size - text_w) / 2, (size - text_h) / 2),
            text,
            fill="#f9fafb",
            font=font,
        )
        img.save(target)


def slugify(name: str) -> str:
    cleaned = name.strip().lower()
    cleaned = re.sub(r"['`]+", "", cleaned)
    cleaned = re.sub(r"[^a-z0-9\s-]", "", cleaned)
    cleaned = re.sub(r"\s+", "-", cleaned)
    if not cleaned:
        return hashlib.sha1(name.encode("utf-8")).hexdigest()[:10]
    return cleaned


def _fandom_portrait_url(item_name: str) -> str | None:
    base = "https://genshin-impact.fandom.com/wiki"
    page_name = item_name.strip().replace(" ", "_")
    filename = f"{page_name}_Portrait.png"
    gallery_url = f"{base}/{page_name}/Gallery?file={filename}"
    try:
        response = requests.get(gallery_url, timeout=10)
        if response.status_code != 200:
            return None
        html = response.text
        media_src = _extract_media_image_src(html)
        if media_src:
            return media_src
        match = re.search(r'<noscript><img[^>]+src="([^"]+)"', html)
        if match:
            return match.group(1)
        match = re.search(r'https://static\.wikia\.nocookie\.net/[^"]+?_Portrait\.png[^"]*', html)
        return match.group(0) if match else None
    except requests.RequestException:
        return None


def _fandom_weapon_icon_url(item_name: str) -> str | None:
    base = "https://genshin-impact.fandom.com/wiki"
    page_name = item_name.strip().replace(" ", "_")
    filename = f"Weapon+{page_name}.png"
    gallery_url = f"{base}/{page_name}?file={filename}"
    try:
        response = requests.get(gallery_url, timeout=10)
        if response.status_code != 200:
            return None
        html = response.text
        match = re.search(r'https://static\.wikia\.nocookie\.net/[^"]+?Weapon[^"]+?\.png', html)
        return match.group(0) if match else None
    except requests.RequestException:
        return None


def _extract_media_image_src(html: str) -> str | None:
    comment_match = re.search(r'<!--\s*media\s*-->', html, re.IGNORECASE)
    if not comment_match:
        return None
    after = html[comment_match.end() :]
    media_match = re.search(
        r'<div class="media"[^>]*>.*?<img[^>]+src="([^"]+)"', after, re.DOTALL
    )
    return media_match.group(1) if media_match else None
