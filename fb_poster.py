import base64
import os
import requests


def upload_to_imgbb(image_path: str, api_key: str) -> str | None:
  try:
    with open(image_path, "rb") as f:
      encoded_image = base64.b64encode(f.read()).decode("utf-8")

    resp = requests.post(
        "https://api.imgbb.com/1/upload",
        data={
            "key": api_key,
            "image": encoded_image,
            "expiration": 86400,  # Auto-delete after 24 hours
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["data"]["url"]
  except Exception as e:
    print("imgbb upload failed:", e)
    return None


def post_photo_to_page(
    image_path: str, caption: str, hashtags: list[str] | None = None
):
  imgbb_key = os.environ.get("IMGBB_API_KEY", "").strip()
  ifttt_key = os.environ.get("IFTTT_WEBHOOK_KEY", "").strip()

  if not imgbb_key or not ifttt_key:
    return {"error": "Missing IMGBB_API_KEY or IFTTT_WEBHOOK_KEY"}

  image_url = upload_to_imgbb(image_path, imgbb_key)
  if not image_url:
    return {"error": "Could not upload image to imgbb"}

  full_caption = caption.strip()
  if hashtags:
    tags_text = " ".join(
        t if t.startswith("#") else f"#{t}" for t in hashtags
    ).strip()
    if tags_text:
      full_caption = f"{full_caption}\n\n{tags_text}".strip()

  webhook_url = (
      f"https://maker.ifttt.com/trigger/post_to_fb/with/key/{ifttt_key}"
  )
  payload = {
      "value1": image_url,
      "value2": full_caption,
  }

  try:
    resp = requests.post(webhook_url, json=payload, timeout=20)
    return {"status": resp.status_code, "response": resp.text}
  except Exception as e:
    return {"error": str(e)}
