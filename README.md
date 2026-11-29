# AI-Powered Tech News Automation Bot

An automated tech and AI news broadcasting pipeline that fetches trending stories from RSS feeds, generates AI-written hooks and captions, designs custom news cards, archives them to a public Telegram channel, and automatically mirrors every post to a Facebook Page via IFTTT.

## Architecture & Workflow

```text
GitHub Actions (Cron / Manual)
       │
       ▼
Python Script (news_and_text.py)
  ├── Fetch RSS Feeds (TechCrunch, The Verge) & Filter Duplicates (seen_news.json)
  ├── Generate Hook, Caption & Hashtags (Google Gemini API)
  └── Design Custom News Card (Pillow / image_maker.py)
       │
       ▼
Public Telegram Channel (Permanent Backup & Trigger)
       │
       ▼
IFTTT Applet (Telegram → Facebook Pages)
       │
       ▼
Facebook Page (Auto-Published Post)
