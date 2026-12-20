"""
Draws the still graphics for a ranking video, following rankings/STYLE_GUIDE.md:

  - the 2-line title at the top, with one highlighted word
  - the "ranking board": rows 1..N that fill in as the video plays
    (gold / silver / bronze numbers for 1-3)
  - an optional tease line (hook version B / C)

Everything is a transparent 1080x1920 PNG that the builder lays over the
video. Emoji are drawn with Apple's color emoji font, since the
Montserrat fonts don't include them.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
BLACK_FONT = FONT_DIR / "Montserrat-Black.ttf"
BOLD_FONT = FONT_DIR / "Montserrat-ExtraBold.ttf"
EMOJI_FONT = "/System/Library/Fonts/Apple Color Emoji.ttc"

WHITE = (255, 255, 255, 255)
STROKE = (0, 0, 0, 255)
HIGHLIGHT = (255, 221, 0, 255)            # the highlighted title word (yellow, like the examples)
RANK_COLORS = {1: (255, 196, 0, 255),     # gold
               2: (205, 212, 224, 255),   # silver
               3: (222, 133, 60, 255)}    # bronze

# Layout (y pixels on the 1080x1920 canvas). TikTok's own buttons cover
# roughly the top 200px and the bottom ~380px, so text stays between them.
TITLE_TOP = 215
TITLE_SIZE = 70
BOARD_TOP = 430
BOARD_ROW_H = 84          # 5 rows -> 430..850; 10 rows shrink to fit
BOARD_LEFT = 52
NUMBER_SIZE = 62
LABEL_SIZE = 50
CLIP_TOP = 890            # the clip sits under the board


_EMOJI_RE = re.compile(
    "([\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\U0001F3FB-\U0001F3FF]+)")


@lru_cache(maxsize=64)
def _font(path: str, size: int):
    return ImageFont.truetype(path, size)


@lru_cache(maxsize=256)
def _emoji_img(chars: str, size: int) -> Image.Image | None:
    """Apple Color Emoji only renders at 160px; draw there, then scale."""
    try:
        f = ImageFont.truetype(EMOJI_FONT, 160)
    except OSError:
        return None
    probe = Image.new("RGBA", (10, 10))
    box = ImageDraw.Draw(probe).textbbox((0, 0), chars, font=f, embedded_color=True)
    w, h = max(1, box[2]), max(1, box[3])
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((0, 0), chars, font=f, embedded_color=True)
    img = img.crop(img.getbbox() or (0, 0, w, h))
    scale = size / 160 * 1.05
    return img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)


def _runs(text: str) -> list:
    """Splits text into [(is_emoji, chunk), ...]."""
    out = []
    for part in _EMOJI_RE.split(text):
        if part:
            out.append((bool(_EMOJI_RE.fullmatch(part)), part))
    return out


def text_width(text: str, font, size: int) -> float:
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    total = 0.0
    for is_emoji, chunk in _runs(text):
        if is_emoji:
            e = _emoji_img(chunk, size)
            total += (e.width if e else 0) + size * 0.12
        else:
            total += d.textlength(chunk, font=font)
    return total


def draw_text(img: Image.Image, xy: tuple, text: str, font, size: int, fill=WHITE, stroke: int = 6) -> float:
    """Draws text (with emoji) left-aligned at xy (top-left). Returns the x
    where it ended."""
    draw = ImageDraw.Draw(img)
    x, y = xy
    asc, _ = font.getmetrics()
    for is_emoji, chunk in _runs(text):
        if is_emoji:
            e = _emoji_img(chunk, size)
            if e:
                x += size * 0.12
                img.alpha_composite(e, (int(x), int(y + asc - e.height * 0.92)))
                x += e.width
        else:
            draw.text((x, y), chunk, font=font, fill=fill, stroke_width=stroke, stroke_fill=STROKE)
            x += draw.textlength(chunk, font=font)
    return x


# ---------------------------------------------------------------------------
# Title
# ---------------------------------------------------------------------------
def split_title(title: str) -> tuple:
    """'Top 5 craziest *speed* moments' -> two lines and the highlighted word.
    A word wrapped in *asterisks* is the highlight; otherwise the first word
    of line 2 is highlighted (like 'Top 5 Funniest / *Interview* Moments')."""
    marked = re.search(r"\*([^*]+)\*", title)
    clean = re.sub(r"\*", "", title).strip()
    words = clean.split()
    if len(words) <= 2:
        lines = [clean, ""]
    else:
        # break after "Top N <word>" when it starts that way, else near the middle
        m = re.match(r"(?i)(top\s+\d+\s+\S+|ranking\s+\S+)\s+(.*)", clean)
        if m and len(m.group(2).split()) >= 1:
            lines = [m.group(1), m.group(2)]
        else:
            k = (len(words) + 1) // 2
            lines = [" ".join(words[:k]), " ".join(words[k:])]
    hl = marked.group(1).strip() if marked else (lines[1].split()[0] if lines[1] else None)
    return lines, hl


def _draw_title(img: Image.Image, title: str, highlight_line2_only: bool = True):
    lines, hl = split_title(title)
    y = TITLE_TOP
    for li, line in enumerate(l for l in lines if l):
        size = TITLE_SIZE
        font = _font(str(BLACK_FONT), size)
        while text_width(line, font, size) > W - 100 and size > 40:
            size -= 4
            font = _font(str(BLACK_FONT), size)
        total = text_width(line, font, size)
        x = (W - total) / 2
        d = ImageDraw.Draw(img)
        space = d.textlength(" ", font=font)
        done_hl = False
        for word in line.split(" "):
            is_hl = hl and not done_hl and word.strip(".,!?").lower() == hl.lower()
            if is_hl:
                done_hl = True
            x = draw_text(img, (x, y), word, font, size, fill=HIGHLIGHT if is_hl else WHITE, stroke=7) + space
        y += int(size * 1.12)


# ---------------------------------------------------------------------------
# Board
# ---------------------------------------------------------------------------
def board_geometry(n: int) -> tuple:
    """Row height and font sizes so N rows fit between the title and the clip."""
    avail = CLIP_TOP - 30 - BOARD_TOP
    row_h = min(BOARD_ROW_H, avail // n)
    scale = row_h / BOARD_ROW_H
    return row_h, int(NUMBER_SIZE * scale), int(LABEL_SIZE * scale)


def _draw_board(img: Image.Image, n: int, labels: dict):
    """labels: {rank: text} for the rows already revealed."""
    row_h, num_size, lab_size = board_geometry(n)
    nfont = _font(str(BLACK_FONT), num_size)
    for rank in range(1, n + 1):
        y = BOARD_TOP + (rank - 1) * row_h
        color = RANK_COLORS.get(rank, WHITE)
        x = draw_text(img, (BOARD_LEFT, y), f"{rank}.", nfont, num_size, fill=color, stroke=6)
        label = labels.get(rank)
        if label:
            size = lab_size
            lfont = _font(str(BLACK_FONT), size)
            max_w = W - 40 - (x + 18)
            while text_width(label, lfont, size) > max_w and size > 26:
                size -= 2
                lfont = _font(str(BLACK_FONT), size)
            # line the label's baseline up with the number's
            dy = nfont.getmetrics()[0] - lfont.getmetrics()[0]
            draw_text(img, (x + 18, y + dy), label, lfont, size, fill=WHITE, stroke=6)


def _draw_tease(img: Image.Image, text: str, y: int, size: int = 58):
    font = _font(str(BLACK_FONT), size)
    while text_width(text, font, size) > W - 120 and size > 30:
        size -= 4
        font = _font(str(BLACK_FONT), size)
    x = (W - text_width(text, font, size)) / 2
    draw_text(img, (x, y), text, font, size, fill=HIGHLIGHT, stroke=7)


def overlay(title: str, n: int, labels: dict, tease: str | None = None, tease_y: int | None = None,
            tease_size: int = 58) -> Image.Image:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _draw_title(img, title)
    _draw_board(img, n, labels)
    if tease:
        _draw_tease(img, tease, tease_y or (BOARD_TOP - 8), tease_size)
    return img


def save_overlay(path: Path, *a, **k) -> Path:
    overlay(*a, **k).save(path)
    return path


def tease_overlay(path: Path, text: str, y: int) -> Path:
    """Just the tease line, on its own transparent layer (hook version B)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _draw_tease(img, text, y, size=54)
    img.save(path)
    return path
