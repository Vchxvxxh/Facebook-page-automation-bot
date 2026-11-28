import re
from PIL import Image, ImageDraw, ImageFont

FONT_REGULAR_PATH = "PlayfairDisplay-Regular.ttf"
FONT_BOLD_PATH = "Montserrat-Black.ttf"

WHITE_COLOR = (255, 255, 255, 255)
RED_COLOR = (255, 59, 48, 255)


def _normalize_formula(text: str) -> list[tuple[str, str]]:
    """
    Returns list of (word, style) where style is one of:
    - "regular": PlayfairDisplay-Regular + White
    - "bold_white": Montserrat-Black + White
    - "bold_red": Montserrat-Black + Red
    """
    clean = " ".join(text.strip().split())
    if not clean:
        return [
            ("New", "regular"),
            ("AI", "bold_white"),
            ("model", "bold_white"),
            ("arrives", "bold_red"),
            ("today", "regular"),
        ]

    # Parse ***red*** and **white_bold** tokens
    token_pattern = re.compile(r"\*\*\*([^*]+?)\*\*\*|\*\*([^*]+?)\*\*|\S+")
    items: list[tuple[str, str]] = []

    for m in token_pattern.finditer(clean):
        tok = m.group(0)
        if tok.startswith("***") and tok.endswith("***"):
            inner_words = tok[3:-3].strip().split()
            for w in inner_words:
                items.append((w, "bold_red"))
        elif tok.startswith("**") and tok.endswith("**"):
            inner_words = tok[2:-2].strip().split()
            for w in inner_words:
                items.append((w, "bold_white"))
        else:
            items.append((tok, "regular"))

    if not items:
        return [("Tech", "bold_red"), ("update", "regular")]

    # Ensure strictly ONE bold_red word
    red_indices = [i for i, (_, st) in enumerate(items) if st == "bold_red"]
    if len(red_indices) == 0:
        # Pick a non-bold_white word if possible
        candidates = [i for i, (_, st) in enumerate(items) if st == "regular"]
        target_red = candidates[len(candidates) // 2] if candidates else 0
        items[target_red] = (items[target_red][0], "bold_red")
        red_indices = [target_red]
    elif len(red_indices) > 1:
        keep_red = red_indices[0]
        for idx in red_indices[1:]:
            items[idx] = (items[idx][0], "bold_white")
        red_indices = [keep_red]

    # Ensure at least 2 bold_white words (if enough words exist)
    white_bold_indices = [i for i, (_, st) in enumerate(items) if st == "bold_white"]
    if len(white_bold_indices) < 2 and len(items) >= 3:
        for i, (w, st) in enumerate(items):
            if st == "regular":
                items[i] = (w, "bold_white")
                white_bold_indices.append(i)
                if len(white_bold_indices) >= 2:
                    break

    # Ensure at least 1 regular word if sentence has 4+ words
    has_regular = any(st == "regular" for _, st in items)
    if not has_regular and len(items) >= 4:
        for i in range(len(items) - 1, -1, -1):
            w, st = items[i]
            if st == "bold_white" and len(white_bold_indices) > 2:
                items[i] = (w, "regular")
                white_bold_indices.remove(i)
                break

    return items


def _create_bottom_gradient(size, max_alpha=195):
    w, h = size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    grad_start = int(h * 0.45)
    span = max(1, h - grad_start)
    for y in range(grad_start, h):
        ratio = (y - grad_start) / span
        alpha = int(max_alpha * (ratio ** 1.4))
        draw.line([(0, y), (w, y)], fill=(0, 0, 0, alpha))
    return overlay


def create_news_card(image_path: str, hook_text: str, output_path: str = "post_card.jpg") -> str:
    target_w, target_h = 1080, 1080
    img = Image.open(image_path).convert("RGBA")

    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    resized_w, resized_h = int(src_w * scale), int(src_h * scale)
    img = img.resize((resized_w, resized_h), Image.Resampling.LANCZOS)

    left = (resized_w - target_w) // 2
    top = (resized_h - target_h) // 2
    card = img.crop((left, top, left + target_w, top + target_h))

    gradient = _create_bottom_gradient((target_w, target_h))
    card = Image.alpha_composite(card, gradient)
    draw = ImageDraw.Draw(card)

    font_size = 48
    line_height = 60
    font_regular = ImageFont.truetype(FONT_REGULAR_PATH, size=font_size)
    font_bold = ImageFont.truetype(FONT_BOLD_PATH, size=font_size)

    styled_words = _normalize_formula(hook_text)

    max_width = target_w - 120
    margin_x = 60
    space_w = draw.textlength(" ", font=font_regular)

    lines = []
    current_line = []
    current_w = 0.0

    for word, style in styled_words:
        if style == "regular":
            font = font_regular
            color = WHITE_COLOR
        elif style == "bold_white":
            font = font_bold
            color = WHITE_COLOR
        else:  # "bold_red"
            font = font_bold
            color = RED_COLOR

        word_w = draw.textlength(word, font=font)
        needed_w = word_w if not current_line else space_w + word_w

        if current_line and (current_w + needed_w > max_width):
            lines.append(current_line)
            current_line = [(word, font, color, word_w)]
            current_w = word_w
        else:
            current_line.append((word, font, color, word_w))
            current_w += needed_w

    if current_line:
        lines.append(current_line)

    total_text_h = len(lines) * line_height
    start_y = target_h - total_text_h - 70

    for idx, line in enumerate(lines):
        line_w = sum(w for _, _, _, w in line) + space_w * max(0, len(line) - 1)
        cursor_x = margin_x + (max_width - line_w) / 2.0
        cursor_y = start_y + idx * line_height

        for word, font, color, word_w in line:
            draw.text((cursor_x + 2, cursor_y + 2), word, font=font, fill=(0, 0, 0, 180))
            draw.text((cursor_x, cursor_y), word, font=font, fill=color)
            cursor_x += word_w + space_w

    final_img = card.convert("RGB")
    final_img.save(output_path, quality=95)
    return output_path
