import re
from PIL import Image, ImageDraw, ImageFont

FONT_REGULAR_PATH = "PlayfairDisplay-Regular.ttf"
FONT_BOLD_PATH = "Montserrat-Black.ttf"


def _ensure_mixed_markers(text: str) -> str:
    clean = " ".join(text.strip().split())
    if not clean:
        return "**Tech Update**"
    if re.search(r"\*\*[^*]+\*\*", clean):
        return clean
    words = clean.split()
    if len(words) == 1:
        return f"**{words[0]}**"
    words[-1] = f"**{words[-1]}**"
    return " ".join(words)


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

    # Center-crop & resize to square card
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    resized_w, resized_h = int(src_w * scale), int(src_h * scale)
    img = img.resize((resized_w, resized_h), Image.Resampling.LANCZOS)

    left = (resized_w - target_w) // 2
    top = (resized_h - target_h) // 2
    card = img.crop((left, top, left + target_w, top + target_h))

    # Add dark gradient at bottom for readable text
    gradient = _create_bottom_gradient((target_w, target_h))
    card = Image.alpha_composite(card, gradient)
    draw = ImageDraw.Draw(card)

    font_size = 48
    line_height = 60
    font_regular = ImageFont.truetype(FONT_REGULAR_PATH, size=font_size)
    font_bold = ImageFont.truetype(FONT_BOLD_PATH, size=font_size)

    styled_text = _ensure_mixed_markers(hook_text)
    tokens = re.findall(r"\*\*[^*]+\*\*|\S+", styled_text)

    max_width = target_w - 120
    margin_x = 60
    space_w = draw.textlength(" ", font=font_regular)

    lines = []
    current_line = []
    current_w = 0.0

    for tok in tokens:
        is_bold = tok.startswith("**") and tok.endswith("**") and len(tok) > 4
        word = tok[2:-2] if is_bold else tok
        font = font_bold if is_bold else font_regular
        word_w = draw.textlength(word, font=font)

        needed_w = word_w if not current_line else space_w + word_w
        if current_line and (current_w + needed_w > max_width):
            lines.append(current_line)
            current_line = [(word, font, word_w)]
            current_w = word_w
        else:
            current_line.append((word, font, word_w))
            current_w += needed_w

    if current_line:
        lines.append(current_line)

    total_text_h = len(lines) * line_height
    start_y = target_h - total_text_h - 70

    for idx, line in enumerate(lines):
        line_w = sum(w for _, _, w in line) + space_w * max(0, len(line) - 1)
        cursor_x = margin_x + (max_width - line_w) / 2.0
        cursor_y = start_y + idx * line_height

        for word, font, word_w in line:
            # Subtle shadow for contrast
            draw.text((cursor_x + 2, cursor_y + 2), word, font=font, fill=(0, 0, 0, 180))
            draw.text((cursor_x, cursor_y), word, font=font, fill=(255, 255, 255, 255))
            cursor_x += word_w + space_w

    final_img = card.convert("RGB")
    final_img.save(output_path, quality=95)
    return output_path
