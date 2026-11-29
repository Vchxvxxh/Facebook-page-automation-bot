import os
import requests


def post_to_telegram(
    image_path: str, caption: str, hashtags: list[str] | None = None
):
  bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
  chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

  if not bot_token or not chat_id:
    return {"error": "Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID"}

  full_caption = caption.strip()
  if hashtags:
    tags_text = " ".join(
        t if t.startswith("#") else f"#{t}" for t in hashtags
    ).strip()
    if tags_text:
      full_caption = f"{full_caption}\n\n{tags_text}".strip()

  full_caption = full_caption[:1024]
  url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"

  try:
    with open(image_path, "rb") as photo_file:
      resp = requests.post(
          url,
          data={"chat_id": chat_id, "caption": full_caption},
          files={"photo": photo_file},
          timeout=30,
      )
    return resp.json()
  except Exception as e:
    return {"error": str(e)}
