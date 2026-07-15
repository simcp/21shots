# Club21 catalogue ingestion

Configuration-driven ingestion of publicly accessible Club21 Shopify catalogue data. The initial `config.yaml` targets IM MEN. It discovers collection pagination, prioritizes embedded structured product data, stores normalized products/variants/images in SQLite, downloads deterministic image files, exports normalized and Shopify CSVs, and reports incomplete records. Missing merchant SKUs remain null.

## Setup

```bash
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt
```

Run `python main.py discover`, `crawl`, `update`, `export`, or `validate`. Generated artifacts are under `data/`, `images/`, `raw/`, `output/`, and `logs/`. Crawls use conservative retries and rate limiting and access only public pages.

`update` rediscovers and revisits listings, upserts by source ID or normalized URL, preserves first-seen timestamps, and marks missing products as not currently listed without deleting them. Image writes are atomic and checksum-aware.

To ingest another Club21 collection, change `brand`, `brand_slug`, `collection_url`, and (if needed) `base_url` in `config.yaml`; core code contains no IM MEN selectors. `shopify_image_source` may be `remote` or `custom_base_url` (which also requires `custom_image_base_url`).

## Tests and Docker

```bash
pytest
docker build -t club21-ingestion .
docker run --rm -v ${PWD}/data:/app/data -v ${PWD}/images:/app/images club21-ingestion crawl
```

Playwright is included as an extensibility dependency for storefronts that require rendering; the stable structured/HTML path is used first.

## Issey Miyake IM MEN news archive

A separate scraper targets the 11-page English US IM MEN news archive without modifying the Club21 database:

```bash
python issey_news.py crawl
```

Its scope is configured in `issey_news_config.yaml`. It stores articles, named product sections, descriptions, and article-body images in `data/issey_news.db`; downloaded files go under `images/issey-news/im-men/`. CSV exports and a run manifest are written to `output/issey-news/`, while optional raw pages are retained under `raw/issey-news/`. Re-running the command upserts articles and images by source URL.
