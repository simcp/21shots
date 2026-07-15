import asyncio
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import update
from sqlalchemy.orm import Session

from .collection_crawler import extract_next_page, extract_product_urls
from .config import Settings
from .database import Product, engine_for, upsert_product
from .fetcher import Fetcher
from .image_downloader import download_product_images
from .product_parser import parse_product
from .utils import atomic_json


async def discover(settings: Settings) -> list[str]:
    fetcher = Fetcher(settings.request_timeout_seconds, settings.max_retries, settings.delay_seconds, settings.user_agent)
    urls, seen_pages, page = set(), set(), settings.collection_url
    try:
        while page and page not in seen_pages:
            seen_pages.add(page); raw = settings.raw_root/"collections"/f"page-{len(seen_pages):03d}.html" if settings.save_raw_pages else None
            html = await fetcher.text(page, raw); new = set(extract_product_urls(html, settings.collection_url, settings.base_url)) - urls; urls.update(new)
            next_page = extract_next_page(html, page, settings.collection_url)
            if not next_page and new: next_page = f"{settings.collection_url}?page={len(seen_pages)+1}"
            if not new: break
            page = next_page
    finally: await fetcher.close()
    result = {"brand":settings.brand,"collection_url":settings.collection_url,"discovered_at":datetime.now(timezone.utc),"product_count":len(urls),"product_urls":sorted(urls)}
    atomic_json(settings.raw_root/"product_urls.json", result); return sorted(urls)


async def crawl(settings: Settings, run_type: str = "crawl") -> dict:
    settings.ensure_directories(); started = datetime.now(timezone.utc); urls = await discover(settings); failed_products=[]; failed_images=[]; processed=variants=images=downloaded=0
    engine = engine_for(settings.database_path)
    with Session(engine) as session:
        session.execute(update(Product).values(is_currently_listed=False)); session.commit()
    fetcher = Fetcher(settings.request_timeout_seconds, settings.max_retries, settings.delay_seconds, settings.user_agent)
    try:
        for position, url in enumerate(urls, 1):
            handle = url.rstrip("/").split("/")[-1]
            print(f"[{position}/{len(urls)}] Processing {handle}", flush=True)
            try:
                raw = settings.raw_root/"products"/f"{handle}.html" if settings.save_raw_pages else None
                html = await fetcher.text(url, raw); product = parse_product(html,url,settings.brand,settings.brand_slug,settings.base_url)
                if settings.download_images: downloaded += await download_product_images(product,settings.image_root,settings.brand_slug,fetcher)
                with Session(engine) as session: upsert_product(session,product)
                processed += 1; variants += len(product.variants); images += len(product.images); failed_images.extend(i.source_url for i in product.images if i.download_status=="failed")
                print(f"  stored {len(product.variants)} variants, {len(product.images)} images", flush=True)
            except Exception as exc:
                failed_products.append({"url":url,"error":str(exc)})
                print(f"  FAILED: {exc}", flush=True)
    finally: await fetcher.close()
    manifest={"brand":settings.brand,"collection_url":settings.collection_url,"run_type":run_type,"status":"completed_with_errors" if failed_products else "completed","started_at":started,"finished_at":datetime.now(timezone.utc),"products_discovered":len(urls),"products_processed":processed,"variants_processed":variants,"images_discovered":images,"images_downloaded":downloaded,"failed_products":failed_products,"failed_images":failed_images}
    atomic_json(settings.output_root/"manifest.json",manifest); return manifest


async def backfill_images(settings: Settings) -> dict:
    """Append gallery images omitted by earlier parser runs without deleting originals."""
    settings.ensure_directories(); engine = engine_for(settings.database_path)
    with Session(engine) as session:
        products = [(p.id, p.handle, p.product_url) for p in session.query(Product).order_by(Product.id)]
    fetcher = Fetcher(settings.request_timeout_seconds, settings.max_retries, settings.delay_seconds, settings.user_agent)
    added = downloaded = 0; failed: list[dict] = []
    try:
        for position, (_, handle, url) in enumerate(products, 1):
            print(f"[{position}/{len(products)}] Checking {handle}", flush=True)
            try:
                raw_path = settings.raw_root / "products" / f"{handle}.html"
                html = raw_path.read_text(encoding="utf-8") if raw_path.exists() else await fetcher.text(url, raw_path if settings.save_raw_pages else None)
                parsed = parse_product(html, url, settings.brand, settings.brand_slug, settings.base_url)
                with Session(engine) as session:
                    db_product = session.query(Product).filter(Product.product_url == url).one()
                    known = {image.source_url for image in db_product.images}
                missing = [image for image in parsed.images if image.source_url not in known]
                if not missing:
                    print("  complete", flush=True); continue
                parsed.images = missing
                if settings.download_images:
                    downloaded += await download_product_images(parsed, settings.image_root, settings.brand_slug, fetcher)
                with Session(engine) as session: upsert_product(session, parsed)
                added += len(missing); print(f"  added {len(missing)} missing images", flush=True)
            except Exception as exc:
                failed.append({"handle": handle, "error": str(exc)}); print(f"  FAILED: {exc}", flush=True)
    finally:
        await fetcher.close()
    result = {"products_checked": len(products), "images_added": added, "images_downloaded": downloaded, "failed_products": failed}
    atomic_json(settings.output_root / "image_backfill_report.json", result); return result
