import os
import requests


def post_photo_to_page(image_path, caption, hashtags):
    webhook_url = os.environ["ZAPIER_WEBHOOK_URL"].strip()
    full_message = f"{caption.strip()}\n\n{' '.join(hashtags).strip()}".strip()

    with open(image_path, "rb") as img_file:
        files = {
            "image": ("post_card.jpg", img_file, "image/jpeg"),
        }
        data = {
            "caption": full_message,
        }
        resp = requests.post(webhook_url, data=data, files=files, timeout=30)

    if resp.status_code not in (200, 201, 202):
        raise RuntimeError(f"Zapier webhook failed ({resp.status_code}): {resp.text}")

    return {"status": "sent_to_zapier", "response": resp.text}
