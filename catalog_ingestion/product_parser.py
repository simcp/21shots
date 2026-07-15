import json
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from .models import ImageData, ProductData, VariantData
from .utils import normalize_image_url, parse_price


def _structured(html: str, expected_handle: str | None = None) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    fallbacks: list[dict] = []
    rich: list[dict] = []
    for script in soup.find_all("script"):
        text = script.string or script.get_text()
        if not text.strip(): continue
        try: value = json.loads(text)
        except (json.JSONDecodeError, TypeError): continue
        candidates = value if isinstance(value, list) else [value]
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            product = candidate.get("product", candidate)
            # Prefer Shopify's richer object over JSON-LD. It exposes merchant
            # SKUs, all variants, option names, and the complete image gallery.
            if isinstance(product, dict) and product.get("variants"):
                if expected_handle and product.get("handle") == expected_handle:
                    return product
                rich.append(product)
            if candidate.get("@type") == "Product":
                fallbacks.append(candidate)
    return rich[-1] if rich else (fallbacks[0] if fallbacks else {})


def parse_product(html: str, url: str, brand: str, collection: str, base_url: str) -> ProductData:
    handle = urlsplit(url).path.rstrip("/").split("/")[-1]
    soup = BeautifulSoup(html, "html.parser"); raw = _structured(html, handle)
    is_ld = raw.get("@type") == "Product"
    title = raw.get("title") or raw.get("name") or (soup.title.get_text(strip=True) if soup.title else handle)
    description_html = raw.get("description") or ""
    description_text = BeautifulSoup(description_html, "html.parser").get_text(" ", strip=True) if description_html else None
    options = raw.get("options", []); option_names = [o.get("name") if isinstance(o, dict) else str(o) for o in options]
    raw_variants = raw.get("variants", [])
    if is_ld:
        offers = raw.get("offers", []); raw_variants = offers if isinstance(offers, list) else [offers]
    variants = []
    for index, v in enumerate(raw_variants):
        vals = v.get("options", [])
        variants.append(VariantData(source_variant_id=str(v.get("id") or v.get("sku") or f"{handle}-{index}"), sku=v.get("sku") or None,
            barcode=v.get("barcode") or None, title=v.get("title") or v.get("name") or "Default Title",
            option1_name=option_names[0] if option_names else None, option1_value=vals[0] if vals else v.get("option1"),
            option2_name=option_names[1] if len(option_names)>1 else None, option2_value=vals[1] if len(vals)>1 else v.get("option2"),
            option3_name=option_names[2] if len(option_names)>2 else None, option3_value=vals[2] if len(vals)>2 else v.get("option3"),
            colour=next((vals[i] for i,n in enumerate(option_names) if n and n.lower() in {"color","colour"} and i<len(vals)), None),
            size=next((vals[i] for i,n in enumerate(option_names) if n and n.lower()=="size" and i<len(vals)), None),
            price=parse_price(v.get("price")), compare_at_price=parse_price(v.get("compare_at_price")), available=bool(v.get("available", v.get("availability") == "https://schema.org/InStock")),
            inventory_status="in_stock" if v.get("available") else "out_of_stock", featured_image_url=(v.get("featured_image") or {}).get("src") if isinstance(v.get("featured_image"),dict) else None))
    raw_images = raw.get("images", [])
    if not raw_images and raw.get("image"):
        raw_images = raw["image"] if isinstance(raw["image"], list) else [raw["image"]]
    images = []
    for i, image in enumerate(raw_images, 1):
        obj = image if isinstance(image, dict) else {"src": image}; src = obj.get("src") or obj.get("url")
        if src: images.append(ImageData(source_image_id=str(obj.get("id")) if obj.get("id") else None, image_position=obj.get("position") or i, source_url=src, highest_resolution_url=normalize_image_url(src, base_url), alt_text=obj.get("alt"), width=obj.get("width"), height=obj.get("height")))
    # Some Club21 themes place the authoritative Shopify product object inside
    # a JavaScript assignment rather than a JSON script. Recover its public
    # image array when it is more complete than JSON-LD/secondary payloads.
    gallery_candidates: list[list[str]] = []
    for match in re.finditer(r'"images"\s*:\s*(\[(?:"(?:\\.|[^"\\])*"\s*,?\s*)+\])', html):
        try:
            urls = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        if urls and all(isinstance(item, str) and "/cdn/shop/files/" in item for item in urls):
            gallery_candidates.append(urls)
    if gallery_candidates:
        gallery = max(gallery_candidates, key=len)
        if len(gallery) > len(images):
            images = [ImageData(image_position=i, source_url=normalize_image_url(src, base_url), highest_resolution_url=normalize_image_url(src, base_url)) for i, src in enumerate(gallery, 1)]
    canonical = soup.find("link", rel="canonical")
    return ProductData(source_product_id=str(raw.get("id")) if raw.get("id") else None, handle=raw.get("handle") or handle, title=title, vendor=raw.get("vendor") or raw.get("brand", {}).get("name") if isinstance(raw.get("brand"),dict) else raw.get("vendor"), brand=brand,
        product_type=raw.get("product_type"), collection=collection, product_url=url, canonical_url=canonical.get("href") if canonical else url,
        description_html=description_html or None, description_text=description_text, tags=raw.get("tags", []) if isinstance(raw.get("tags",[]),list) else [], available_for_sale=any(v.available for v in variants), variants=variants, images=images)
