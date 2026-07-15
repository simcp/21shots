import csv
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .config import Settings
from .database import Image, Product, Variant


def _write(path: Path, headers: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=headers, extrasaction="ignore"); writer.writeheader(); writer.writerows(rows)


def export_all(session: Session, settings: Settings) -> None:
    products = session.scalars(select(Product).options(selectinload(Product.variants), selectinload(Product.images))).all()
    product_rows = [{c.name: getattr(p,c.name) for c in Product.__table__.columns} for p in products]
    variant_rows = [{c.name: getattr(v,c.name) for c in Variant.__table__.columns} for p in products for v in p.variants]
    image_rows = [{c.name: getattr(i,c.name) for c in Image.__table__.columns} for p in products for i in p.images]
    _write(settings.output_root/"products.csv", [c.name for c in Product.__table__.columns], product_rows)
    _write(settings.output_root/"variants.csv", [c.name for c in Variant.__table__.columns], variant_rows)
    _write(settings.output_root/"images.csv", [c.name for c in Image.__table__.columns], image_rows)
    headers = ["Handle","Title","Body (HTML)","Vendor","Product Category","Type","Tags","Published","Option1 Name","Option1 Value","Option2 Name","Option2 Value","Option3 Name","Option3 Value","Variant SKU","Variant Price","Variant Compare At Price","Variant Barcode","Variant Requires Shipping","Variant Taxable","Image Src","Image Position","Image Alt Text","Status"]
    rows = []
    for product in products:
        count = max(1, len(product.variants), len(product.images))
        for idx in range(count):
            variant = product.variants[idx] if idx < len(product.variants) else None; image = product.images[idx] if idx < len(product.images) else None
            image_src = image.highest_resolution_url if image else ""
            if image and settings.shopify_image_source == "custom_base_url": image_src = settings.custom_image_base_url.rstrip("/") + "/" + image.local_path.replace("\\","/")
            rows.append({"Handle": product.handle,"Title": product.title if idx==0 else "","Body (HTML)": product.description_html if idx==0 else "","Vendor": product.vendor if idx==0 else "","Product Category": product.category if idx==0 else "","Type": product.product_type if idx==0 else "","Tags": product.tags if idx==0 else "","Published": "TRUE" if product.is_currently_listed else "FALSE","Option1 Name": variant.option1_name if variant else "","Option1 Value": variant.option1_value if variant else "","Option2 Name": variant.option2_name if variant else "","Option2 Value": variant.option2_value if variant else "","Option3 Name": variant.option3_name if variant else "","Option3 Value": variant.option3_value if variant else "","Variant SKU": variant.sku if variant else "","Variant Price": variant.price if variant else "","Variant Compare At Price": variant.compare_at_price if variant else "","Variant Barcode": variant.barcode if variant else "","Variant Requires Shipping":"TRUE","Variant Taxable":"TRUE","Image Src": image_src,"Image Position": image.image_position if image else "","Image Alt Text": image.alt_text if image else "","Status":product.published_status})
    _write(settings.output_root/"shopify_products.csv", headers, rows)
