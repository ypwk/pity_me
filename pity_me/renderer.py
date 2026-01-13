from __future__ import annotations

from pathlib import Path
import hashlib
import random
from typing import List

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

from .assets import AssetManager
from .models import TierList, BannerType, Tier
from .themes import FontManager, Theme


def render_tierlist(
    tierlist: TierList,
    theme: Theme,
    asset_manager: AssetManager,
    banner_type: BannerType,
    output_path: Path,
) -> None:
    width, height = 1200, 2400
    image = Image.new("RGBA", (width, height), color="#0b1026")
    draw = ImageDraw.Draw(image)
    _draw_background(draw, width, height, theme)

    font_manager = FontManager()
    title_font = font_manager.resolve(theme.fonts.get("title"), 96)
    subtitle_font = font_manager.resolve(theme.fonts.get("body"), 36)
    tier_font = font_manager.resolve(theme.fonts.get("tier"), 48)
    caption_font = font_manager.resolve(theme.fonts.get("caption"), 28)

    title_text = "6I7Y ME"
    title_w, title_h = _measure_text(draw, title_text, title_font)
    draw.text(
        (int((width - title_w) / 2), 60),
        title_text,
        font=title_font,
        fill=theme.text.get("title", "#ffffff"),
    )
    subtitle_text = f"{banner_type.value.title()} Banner"
    subtitle_w, _ = _measure_text(draw, subtitle_text, subtitle_font)
    subtitle_y = 60 + title_h + 32
    draw.text(
        (int((width - subtitle_w) / 2), subtitle_y),
        subtitle_text,
        font=subtitle_font,
        fill=theme.text.get("subtitle", "#d1d5db"),
    )

    card_top = 240
    card_gap = 24
    card_height = _calculate_card_height(
        height, card_top, card_gap, len(tierlist.tiers)
    )
    card_width = int(theme.card.get("width", 920))
    card_x = int((width - card_width) / 2)
    uniform_tile_size = _compute_uniform_tile_size(
        tierlist,
        theme,
        card_width,
        card_height,
    )
    for index, tier in enumerate(tierlist.tiers):
        card_y = card_top + index * (card_height + card_gap)
        _draw_tier_card(
            image=image,
            draw=draw,
            tier=tier,
            theme=theme,
            asset_manager=asset_manager,
            banner_type=banner_type,
            position=(card_x, card_y),
            size=(card_width, card_height),
            accent=theme.accents[index % max(1, len(theme.accents))],
            tier_font=tier_font,
            caption_font=caption_font,
            tile_size_override=uniform_tile_size,
            tier_index=index,
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(output_path, format="PNG")


def _draw_background(
    draw: ImageDraw.ImageDraw, width: int, height: int, theme: Theme
) -> None:
    colors = theme.background.get("colors", ["#0b1026", "#1e3a8a", "#22d3ee"])
    for y in range(height):
        blend = y / max(1, height - 1)
        color = _blend_multi(colors, blend)
        draw.line([(0, y), (width, y)], fill=color)
    grid = theme.background.get("grid")
    if grid:
        _draw_grid(draw, width, height, grid)


def _blend_multi(colors: List[str], t: float) -> str:
    if len(colors) == 1:
        return colors[0]
    step = 1 / (len(colors) - 1)
    idx = min(int(t / step), len(colors) - 2)
    local_t = (t - idx * step) / step
    return _blend(colors[idx], colors[idx + 1], local_t)


def _blend(a: str, b: str, t: float) -> str:
    ar, ag, ab = _hex_to_rgb(a)
    br, bg, bb = _hex_to_rgb(b)
    r = int(ar + (br - ar) * t)
    g = int(ag + (bg - ag) * t)
    b = int(ab + (bb - ab) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore


def _measure_text(draw: ImageDraw.ImageDraw, text: str, font) -> tuple[int, int]:
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0], box[3] - box[1]


def _calculate_card_height(height: int, top: int, gap: int, count: int) -> int:
    available = height - top - gap * (count - 1) - 80
    return max(200, int(available / max(1, count)))


def _draw_tier_card(
        image: Image.Image,
        draw: ImageDraw.ImageDraw,
        tier: Tier,
        theme: Theme,
        asset_manager: AssetManager,
        banner_type: BannerType,
        position: tuple[int, int],
        size: tuple[int, int],
        accent: str,
        tier_font,
        caption_font,
        tile_size_override: int | None,
        tier_index: int,          # ← new parameter
    ) -> None:
    x, y = position
    w, h = size

    label = tier.label().upper()
    portraits = tier.items

    gap = int(theme.card.get("gap", 12))
    tile_size = tile_size_override or int(theme.card.get("tile_size", 200))
    padding_bottom = 16
    debug = bool(theme.card.get("debug", False))

    # ============================
    # GREEN BOX (TEXT AREA)
    # ============================
    pad_x = 24
    pad_y = 16
    after_title_gap = 12

    label_w, _ = _measure_text(draw, label, tier_font)

    label_ascent, label_descent = tier_font.getmetrics()
    caption_ascent = caption_descent = 0
    if tier.caption:
        caption_ascent, caption_descent = caption_font.getmetrics()

    line_ascent = max(label_ascent, caption_ascent)
    line_descent = max(label_descent, caption_descent)
    line_h = line_ascent + line_descent

    text_top = y
    text_bottom = y + pad_y * 2 + line_h
    text_box_h = text_bottom - text_top

    baseline_y = text_top + pad_y + line_ascent
    text_x = x + pad_x

    draw.text(
        (text_x, baseline_y - label_ascent),
        label,
        font=tier_font,
        fill=theme.text.get("tier_label", "#fff"),
    )
    if tier.caption:
        draw.text(
            (text_x + label_w + after_title_gap, baseline_y - caption_ascent),
            tier.caption,
            font=caption_font,
            fill=theme.text.get("caption", "#fbbf24"),
        )

    if not portraits:
        return

    # ============================
    # BLUE BOX (GRID AREA)
    # ============================
    blue_top = text_bottom
    blue_bottom = y + h - padding_bottom
    blue_h = blue_bottom - blue_top

    if not portraits:
        return

    # Alternate 6 / 7 per tier
    count = len(portraits)

    # Available width
    inner_w = w - gap * 2
    total_gap_w = gap * (count - 1)

    # Scale tile size to fit
    fitted_tile_size = min(
        tile_size,
        (inner_w - total_gap_w) // count,
        blue_h,
    )

    if fitted_tile_size <= 0:
        return

    # Center vertically
    row_y = blue_top + (blue_h - fitted_tile_size) // 2

    # Center horizontally
    total_row_w = count * fitted_tile_size + total_gap_w
    start_x = x + (w - total_row_w) // 2

    px = start_x
    for item in portraits:
        _paste_portrait(
            image=image,
            px=px,
            py=row_y,
            tile_size=fitted_tile_size,
            item=item,
            asset_manager=asset_manager,
            banner_type=banner_type,
            mask_text="6" if tier_index % 2 == 0 else "7",
            mask_font_name=None,
        )
        px += fitted_tile_size + gap

    # ============================
    # DEBUG BOXES
    # ============================
    if debug:
        draw.rectangle([x, y, x + w, y + h], outline="#ef4444", width=2)
        draw.rectangle([x, text_top, x + w, text_bottom], outline="#22c55e", width=2)
        draw.rectangle([x, blue_top, x + w, blue_bottom], outline="#3b82f6", width=2)


def _draw_grid(draw: ImageDraw.ImageDraw, width: int, height: int, grid: dict) -> None:
    size = int(grid.get("size", 32))
    color = grid.get("color", "#d9dee5")
    opacity = float(grid.get("opacity", 0.25))
    line = _apply_alpha(color, opacity)
    for x in range(0, width, size):
        draw.line([(x, 0), (x, height)], fill=line)
    for y in range(0, height, size):
        draw.line([(0, y), (width, y)], fill=line)


def _apply_alpha(color: str, opacity: float) -> tuple[int, int, int, int]:
    r, g, b = _hex_to_rgb(color)
    alpha = max(0, min(255, int(255 * opacity)))
    return (r, g, b, alpha)


def _paste_portrait(
    image: Image.Image,
    px: int,
    py: int,
    tile_size: int,
    item: str,
    asset_manager: AssetManager,
    banner_type: BannerType,
    mask_text: str | None,
    mask_font_name: str | None,
) -> None:
    portrait_path = asset_manager.get_portrait(item, banner_type)
    portrait = Image.open(portrait_path).convert("RGBA")
    portrait = ImageOps.fit(
        portrait, (tile_size, tile_size), method=Image.LANCZOS, centering=(0.5, 0.5)
    )
    alpha = portrait.getchannel("A")
    if mask_text:
        text_mask = _text_mask(tile_size, mask_text, mask_font_name)
        combined_mask = ImageChops.multiply(alpha, text_mask)
        image.paste(portrait, (px, py), combined_mask)
        return
    mask = Image.new("L", (tile_size, tile_size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle([0, 0, tile_size, tile_size], radius=16, fill=255)
    combined_mask = ImageChops.multiply(alpha, mask)
    image.paste(portrait, (px, py), combined_mask)


def _stable_seed(value: str) -> int:
    return int(hashlib.sha1(value.encode("utf-8")).hexdigest(), 16) % (10**8)


def _compute_uniform_tile_size(
    tierlist: TierList,
    theme: Theme,
    card_width: int,
    card_height: int,
) -> int | None:
    if not theme.card.get("uniform_tiles", False):
        return None
    max_items = max((len(tier.items) for tier in tierlist.tiers), default=0)
    if max_items == 0:
        return None
    max_cols = max(1, min(6, max_items))
    cols = min(max_cols, max_items)
    rows_needed = max(1, (max_items + cols - 1) // cols)
    gap = int(theme.card.get("gap", 12))
    grid_top_offset = 100 + 48
    available_height = max(1, card_height - grid_top_offset - 16)
    max_tile_width = int((card_width - gap * (cols - 1)) / cols)
    max_tile_height = int((available_height - gap * (rows_needed - 1)) / rows_needed)
    desired = int(theme.card.get("tile_size", 200))
    return max(80, min(desired, max_tile_width, max_tile_height))


def _text_mask(tile_size: int, text: str, font_name: str | None) -> Image.Image:
    mask = Image.new("L", (tile_size, tile_size), 0)
    draw = ImageDraw.Draw(mask)

    stroke_width = max(2, int(tile_size * 0.012))
    letter_spacing = -max(1, int(tile_size * 0.))  # ← tighter letters

    font = _fit_text_font(draw, text, tile_size, font_name, stroke_width)

    box = draw.textbbox(
        (0, 0),
        text,
        font=font,
        stroke_width=stroke_width,
        spacing=0,
    )
    text_w = box[2] - box[0]
    text_h = box[3] - box[1]

    x = (tile_size - text_w) // 2 - box[0]
    y = (tile_size - text_h) // 2 - box[1]

    draw.text(
        (x, y),
        text,
        font=font,
        fill=255,
        stroke_width=stroke_width,
        stroke_fill=255,
        spacing=letter_spacing,
    )
    return mask

def _fit_text_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    tile_size: int,
    font_name: str | None,
    stroke_width: int,
) -> ImageFont.FreeTypeFont:
    font_manager = FontManager()
    size = int(tile_size * 1.05)
    while size > 12:
        font = font_manager.resolve(font_name or "Arial Black", size)
        box = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
        if (box[2] - box[0]) <= tile_size * 1.2 and (
            box[3] - box[1]
        ) <= tile_size * 1.2:
            return font
        size -= 4
    return font_manager.resolve(font_name or "Arial Black", 12)
