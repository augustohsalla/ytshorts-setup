# Trend sources: notes

## YouTube Data API v3
- `search.list` with `type=video&videoDuration=short&order=viewCount&publishedAfter=...` returns videos under 4 minutes. The script then keeps the ones that are 3 minutes or less, which is the Shorts limit. The API has no "is a Short" flag, so some short horizontal videos slip through.
- `videos.list?chart=mostPopular` still works by region and category, but it's general rather than Shorts-specific. YouTube retired the public Trending page in July 2025 and replaced it with category charts, so treat "mostPopular" as a weak signal.
- Quota: 10,000 units a day per Google Cloud project. A search costs 100 units, and videos.list and channels.list cost 1 each. That's about 90 keyword searches a day.
- Get the key at console.cloud.google.com, enable "YouTube Data API v3", then go to Credentials and create an API key. Keep it in an env var and don't paste it into files.

## Other sources (manual or browser)
- **YouTube search autocomplete**: type the niche keyword plus a letter in the search box to see what people are searching for.
- **Google Trends** (YouTube Search filter): which topics are rising.
- **TikTok Creative Center**: trending hashtags, songs and creators by region. Often ahead of Shorts.
- **Reddit**: the niche's subreddits sorted by Hot or Top this week, to see the questions people are asking.
- **Third-party scrapers** (Apify and similar) can provide Shorts-only trend data. They're paid, and you should check each one's terms.

## Verify before relying on
API and platform details change. Check the official docs if something behaves differently:
https://developers.google.com/youtube/v3
