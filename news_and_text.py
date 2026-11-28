import json
import os
import feedparser
from google import genai

RSS_FEEDS = [
    "https://techcrunch.com/feed/",
    "https://www.theverge.com/rss/index.xml",
]
SEEN_FILE = "seen_news.json"

def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_seen(seen_list):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(seen_list[-200:], f, ensure_ascii=False, indent=2)

def get_latest_news(seen_links):
    for url in RSS_FEEDS:
        feed = feedparser.parse(url)
        for entry in feed.entries[:10]:
            link = entry.get("link", "").strip()
            title = entry.get("title", "").strip()
            summary = entry.get("summary", "").strip()
            if link and title and link not in seen_links:
                return {
                    "title": title,
                    "summary": summary[:400],
                    "link": link,
                }
    return None

def generate_post_text(news):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
Create a Facebook post package from this tech/AI news in clean English.
Return ONLY valid JSON with keys: "hook", "caption", "hashtags".

Rules:
- "hook": short, punchy 1 sentence (max 10 words) to place over a dark bottom gradient on an image.
- "caption": clear, engaging 2-3 short sentences based strictly on the news. Do not invent facts.
- "hashtags": list of 4 relevant hashtags (e.g. ["#AI", "#TechNews", "#Innovation", "#FutureTech"]).

News Title: {news["title"]}
News Summary: {news["summary"]}
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    return json.loads(response.text)

if __name__ == "__main__":
    seen = load_seen()
    news = get_latest_news(seen)
    if not news:
        print("No new news found.")
    else:
        data = generate_post_text(news)
        seen.append(news["link"])
        save_seen(seen)
        print("HOOK:", data["hook"])
        print("CAPTION:", data["caption"])
        print("HASHTAGS:", " ".join(data["hashtags"]))
