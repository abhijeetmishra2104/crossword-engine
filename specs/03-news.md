# 03 News for one day

**Goal:** `load_day("2026-12-28")` returns that day's Indian news as clean articles with a topic and
a published date, fetched once and cached. Past days must work, not only today.

**Needs:** 01. **Runs beside:** 04, 05, 06, 10. **Blocks:** 07.

**Owns:** `src/xword/news/`, `tests/news/`, `outputs/news_index/` (headlines and links only).

## What was checked on 2026-12-31 (verify again, sites change)

- `https://indianexpress.com/sitemap.xml?yyyy=2026&mm=12&dd=28` returns 160 to 250 article links for
  that exact day. The section is in the path: `/article/sports/cricket/...`,
  `/article/entertainment/...`, `/article/business/...`, `/article/technology/...`, `/article/india/...`.
- Article pages download with a normal browser User-Agent. `trafilatura.extract(html,
  output_format="json", with_metadata=True)` gave 380 to 870 words and the right date.
- `https://indianexpress.com/robots.txt` allows `/article/`.
- `https://www.thehindu.com/sitemap/archive/all/20261228_1.xml` returns dated links with sections in
  the path (`/sport/`, `/entertainment/`, `/business/`, `/sci-tech/`, `/news/national/`).
  Article pages were not tested.
- GDELT works for any day and needs no key:
  `https://api.gdeltproject.org/api/v2/doc/doc?query=sourcecountry:IN%20sourcelang:english&mode=artlist&maxrecords=250&format=json&startdatetime=20261228000000&enddatetime=20261228235959`
  but returns many small aggregator sites and no section.
- Blocked or today-only: thehindu.com/archive pages (403), ndtv.com sitemap (403), Hindustan Times,
  Mint and Times of India sitemaps (today only).

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| Main source | Indian Express daily sitemap | live RSS (cannot reach past days), paid news APIs |
| Second source | The Hindu dated sitemap, only if its article pages download; time-box 30 minutes, then skip and say so in the handoff | scraping blocked sites |
| Last resort | GDELT, restricted to an allow-list of well-known Indian domains, only if a day ends up with fewer than 8 articles in a main topic | GDELT as the main source (no sections, noisy) |
| Text extraction | `trafilatura` | newspaper3k (unmaintained), LLM extraction |
| Topic | from the URL section with the table below; no model call | LLM classification (cost, drift) |
| Day boundary | Indian Standard Time. Keep an article only if its own published date in IST equals the requested day | trusting the sitemap alone |
| Volume | at most 20 articles per main topic and 8 of `other` per day, taken in sitemap order after filtering | everything (slow, noisy) |
| Politeness | 1 request per second per host, 20 s timeout, 2 retries, raw HTML cached on disk; a normal desktop browser User-Agent | parallel hammering |
| Storage | `$XWORD_CACHE_DIR/news/<date>.json` holds the full `NewsDay` (not in git). `outputs/news_index/<date>.json` holds id, title, url, date, topic, source only (in git) | committing article bodies |

**Topic table** (first matching path segment wins; unknown goes to `other`):

| Topic | Indian Express | The Hindu |
|---|---|---|
| `sports` | `sports` | `sport` |
| `entertainment` | `entertainment` | `entertainment` |
| `current_affairs` | `india`, `political-pulse`, `business`, `technology`, `world`, `explained`, `elections` | `news/national`, `news/international`, `business`, `sci-tech/technology` |
| `other` | `cities`, `lifestyle`, `education`, `legal-news`, `trending`, everything else | everything else |
| dropped | `opinion`, `horoscope`, `photos`, `videos`, `web-stories`, `brand`, live blogs (`live-updates` in the URL) | `opinion`, `crossword` |

## Build steps

1. `sources.py`: `list_urls(date) -> list[Link(url, section, source)]` per source. Parse sitemap XML
   with the standard library.
2. `fetch.py`: polite cached downloader (`$XWORD_CACHE_DIR/html/<sha1>.html`).
3. `extract.py`: HTML to `Article`. Drop if the body has fewer than 120 words, the title is empty,
   or the published date in IST is not the requested day. Trim bodies to 900 words. Strip
   boilerplate lines ("Also Read", "Click here", newsletter and subscription prompts).
4. `topics.py`: the table above as data.
5. `day.py`: `load_day(date, refresh=False)`: return the cached `NewsDay` if present; otherwise list,
   filter by topic caps, fetch, extract, de-duplicate by normalised title, save both files. Articles
   are ordered by topic then URL so the result is stable.
6. `cli.py`: `xword fetch [--dates D ...] [--refresh]`. With no dates it fetches the validation and
   training dates from settings. It prints one line per day: counts per topic and the source mix.
   Exit non-zero if any day has fewer than 6 articles in any of the three main topics.
7. Fetch and inspect the 8 days 2026-12-21 to 2026-12-28. Read 10 random articles end to end and fix
   whatever junk you see (bylines, photo captions, related-story lines).

## Tests

Offline (`tests/news/`), using small saved samples you add under `tests/news/samples/` (a sitemap
excerpt and three article pages cut down to their main markup; keep each under 40 KB):

- sitemap parsing returns the links and sections of the sample.
- the topic table maps 12 real example URLs correctly, including a dropped one.
- extraction of the three samples gives a title, at least 120 words, the right IST date; an article
  published 23:50 UTC is assigned to the next IST day.
- an article whose date is the day before is dropped.
- `load_day` with the network replaced by a fake fetcher: caps are respected, duplicates removed,
  order stable across two runs, the second call reads the cache and makes no request, the index file
  contains no `text` field.
- every `Article` validates and `published_date == date`.

Live (marked `live`): `load_day("2026-12-28", refresh=True)` has at least 8 articles in each main
topic and every article's `published_date` is `2026-12-28`.

## Acceptance

```
make test
uv run xword fetch                         # 8 days, counts per topic printed, exit 0
uv run python -c "from xword.news import load_day; d=load_day('2026-12-26'); print(len(d.articles), {a.topic for a in d.articles})"
```

## Commit batches

1. "Add news source listing and the topic table with tests"
2. "Add the polite cached downloader and article extraction with tests"
3. "Add load_day, the fetch command and the committed headline index"
4. "Add the fetched headline indexes for the training and validation days"
5. "Hand off agent 03" (handoff: articles per day per topic, which sources ended up used, junk
   patterns removed, any day that was thin)

Then follow section 9 of the contracts.
