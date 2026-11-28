import os
import textwrap
from PIL import Image, ImageDraw, ImageFilter, ImageFont

def get_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def create_news_card(image_path, hook_text, output_path="post_card.jpg"):
    img = Image.open(image_path).convert("RGBA")

    # Standard 1200x675 landscape card without stretching or distorting aspect ratio
    target_w, target_h = 1200, 675
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    new_w, new_h = int(src_w * scale), int(src_h * scale)
    img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    img = img.crop((left, top, left + target_w, top + target_h))

    # Bottom black gradient overlay
    gradient_h = int(target_h * 0.45)
    overlay = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    grad = Image.new("L", (1, gradient_h))
    for y in range(gradient_h):
        alpha = int(235 * ((y / gradient_h) ** 1.6))
        grad.putpixel((0, y), alpha)
    grad_resized = grad.resize((target_w, gradient_h), Image.Resampling.BICUBIC)
    overlay.paste((0, 0, 0), (0, target_h - gradient_h), grad_resized)

    combined = Image.alpha_composite(img, overlay)

    # Draw hook text near bottom
    draw = ImageDraw.Draw(combined)
    font = get_font(44)
    lines = textwrap.wrap(hook_text.strip(), width=36)[:3]

    line_height = 54
    total_text_h = len(lines) * line_height
    y_start = target_h - total_text_h - 36

    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        text_w = bbox[2] - bbox[0]
        x = (target_w - text_w) // 2
        y = y_start + i * line_height

        # Subtle shadow for crisp readability
        draw.text((x + 2, y + 2), line, font=font, fill=(0, 0, 0, 220))
        draw.text((x, y), line, font=font, fill=(255, 255, 255, 255))

    final_img = combined.convert("RGB")
    final_img.save(output_path, quality=92)
    return output_path
