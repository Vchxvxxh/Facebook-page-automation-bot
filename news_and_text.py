import json
import os
import re
import socket
import feedparser
import requests
from google import genai
from image_maker import create_news_card

# Prevent any socket/RSS call from hanging forever
socket.setdefaulttimeout(15)

RSS_FEEDS = [
    "https://techcrunch.com/feed/",
    "https://www.theverge.com/rss/index.xml",
]
SEEN_FILE = "seen_news.json"
RAW_IMAGE_FILE = "raw_news_image.jpg"


def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_seen(seen_list):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(seen_list[-200:], f, ensure_ascii=False, indent=2)


def extract_image_url(entry):
    for key in ("media_content", "media_thumbnail"):
        items = entry.get(key)
        if items and isinstance(items, list) and items[0].get("url"):
            return items[0]["url"]

    for enc in entry.get("enclosures", []):
        if enc.get("type", "").startswith("image/") and enc.get("href"):
            return enc["href"]

    html_blob = ""
    if entry.get("summary"):
        html_blob += entry["summary"]
    if entry.get("content"):
        html_blob += " ".join(c.get("value", "") for c in entry["content"])

    match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', html_blob, re.IGNORECASE)
    if match:
        return match.group(1)

    return None


def download_image(url, save_path=RAW_IMAGE_FILE):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=12)
        resp.raise_for_status()
        with open(save_path, "wb") as f:
            f.write(resp.content)
        return save_path
    except Exception as e:
        print("Image download failed:", e)
        return None


def get_latest_news(seen_links):
    for url in RSS_FEEDS:
        print("Fetching feed:", url)
        feed = feedparser.parse(url)
        print("Entries found:", len(feed.entries))
        for entry in feed.entries[:10]:
            link = entry.get("link", "").strip()
            title = entry.get("title", "").strip()
            summary = re.sub(r"<[^>]+>", "", entry.get("summary", "")).strip()
            img_url = extract_image_url(entry)
            if link and title and img_url and link not in seen_links:
                return {
                    "title": title,
                    "summary": summary[:400],
                    "link": link,
                    "image_url": img_url,
                }
    return None


def generate_post_text(news):
    print("Calling Gemini API...")
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
Create a post package from this tech/AI news in clean English.
Return ONLY valid JSON with keys: "hook", "caption", "hashtags".

Rules:
- "hook": short, punchy 1 sentence (max 10 words) to place over a dark bottom gradient on an image. Use two markers: wrap 2 to 3 key words in double asterisks like **AI chip** for bold emphasis, AND wrap ONLY ONE single most important word in triple asterisks like ***breakthrough*** for red highlight. Every sentence must include both **...** (2-3 words) and ***...*** (1 word).
- "caption": clear, engaging 2-3 short sentences based strictly on the news. Do not invent facts.
- "hashtags": list of 4 relevant hashtags (e.g. ["#AI", "#TechNews", "#Innovation", "#FutureTech"]).

News Title: {news["title"]}
News Summary: {news["summary"]}
"""
    models_to_try = ["gemini-3.8-flash", "gemini-2.5-flash-lite", "gemini-2.5-flash"]

    for model_name in models_to_try:
        try:
            print("Trying model:", model_name)
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            return json.loads(response.text)
        except Exception as e:
            print(f"Model {model_name} failed: {e}")

    short_hook = " ".join(news["title"].split()[:8])
    return {
        "hook": short_hook,
        "caption": f"{news['title']}. {news['summary'][:180]}",
        "hashtags": ["#TechNews", "#AI", "#Innovation", "#Updates"],
    }


def post_to_telegram(image_path: str, caption: str, hashtags: list[str] | None = None):
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    if not bot_token or not chat_id:
        return {"error": "Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID"}

    full_caption = caption.strip()
    if hashtags:
        tags_text = " ".join(t if t.startswith("#") else f"#{t}" for t in hashtags).strip()
        if tags_text:
            full_caption = f"{full_caption}\n\n{tags_text}".strip()

    # Telegram photo caption limit is 1024 characters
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


if __name__ == "__main__":
    print("Starting script...")
    seen = load_seen()
    news = get_latest_news(seen)
    if not news:
        print("No new news with image found.")
    else:
        print("Selected news:", news["title"])
        print("Image URL:", news["image_url"])
        img_file = download_image(news["image_url"])
        if not img_file:
            print("Could not download news image.")
        else:
            data = generate_post_text(news)
            card_path = create_news_card(img_file, data["hook"], "post_card.jpg")
            tg_res = post_to_telegram(card_path, data["caption"], data["hashtags"])
            seen.append(news["link"])
            save_seen(seen)
            print("SENT TO TELEGRAM:", tg_res)
            print("HOOK:", data["hook"])
            print("CAPTION:", data["caption"])
            print("HASHTAGS:", " ".join(data["hashtags"]))
