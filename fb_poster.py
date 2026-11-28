import os
import requests


def post_photo_to_page(image_path, caption, hashtags):
    bot_token = os.environ["TELEGRAM_BOT_TOKEN"].strip()
    chat_id = os.environ["TELEGRAM_CHAT_ID"].strip()

    full_caption = f"{caption.strip()}\n\n{' '.join(hashtags).strip()}".strip()
    if len(full_caption) > 1024:
        full_caption = full_caption[:1021] + "..."

    url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"

    with open(image_path, "rb") as img_file:
        resp = requests.post(
            url,
            data={
                "chat_id": chat_id,
                "caption": full_caption,
            },
            files={
                "photo": ("post_card.jpg", img_file, "image/jpeg"),
            },
            timeout=30,
        )

    result = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
    if resp.status_code != 200 or not result.get("ok"):
        raise RuntimeError(f"Telegram sendPhoto failed ({resp.status_code}): {resp.text}")

    return {"status": "sent_to_telegram", "message_id": result.get("result", {}).get("message_id")}
