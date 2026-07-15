from pathlib import Path
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from PIL import Image as PILImage

from .database import Image, Product, Variant
from .utils import atomic_json


def validate(session: Session, output: Path, discovered: int = 0) -> dict:
    products = session.scalars(select(Product)).all(); variants = session.scalars(select(Variant)).all(); images = session.scalars(select(Image)).all()
    broken, unreadable = [], []
    for image in images:
        if image.local_path and not Path(image.local_path).exists(): broken.append(image.local_path)
        elif image.local_path:
            try: PILImage.open(image.local_path).verify()
            except Exception: unreadable.append(image.local_path)
    dup_skus = [x for x,n in session.execute(select(Variant.sku,func.count()).where(Variant.sku.is_not(None)).group_by(Variant.sku).having(func.count()>1))]
    report = {"total_discovered_products":discovered,"total_stored_products":len(products),"products_without_descriptions":[p.handle for p in products if not p.description_text],"products_without_images":[p.handle for p in products if not p.images],"products_without_variants":[p.handle for p in products if not p.variants],"variants_without_skus":[v.source_variant_id for v in variants if not v.sku],"duplicate_non_null_skus":dup_skus,"broken_local_image_paths":broken,"unreadable_image_files":unreadable,"duplicate_image_checksums":[x for x,n in session.execute(select(Image.checksum,func.count()).where(Image.checksum.is_not(None)).group_by(Image.checksum).having(func.count()>1))],"missing_prices":[v.source_variant_id for v in variants if v.price is None],"invalid_prices":[v.source_variant_id for v in variants if v.price is not None and v.price < 0],"failed_image_downloads":[i.source_url for i in images if i.download_status=="failed"],"products_no_longer_found":[p.handle for p in products if not p.is_currently_listed]}
    atomic_json(output, report); return report
