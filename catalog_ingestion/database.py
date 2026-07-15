from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from .models import ProductData
from .utils import content_hash


class Base(DeclarativeBase): pass


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("collection", "handle"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    source_product_id: Mapped[str | None] = mapped_column(String, unique=True)
    handle: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    vendor: Mapped[str | None] = mapped_column(String)
    brand: Mapped[str] = mapped_column(String)
    product_type: Mapped[str | None] = mapped_column(String)
    category: Mapped[str | None] = mapped_column(String)
    collection: Mapped[str] = mapped_column(String)
    description_html: Mapped[str | None] = mapped_column(Text)
    description_text: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[str | None] = mapped_column(Text)
    product_url: Mapped[str] = mapped_column(String, unique=True)
    canonical_url: Mapped[str | None] = mapped_column(String)
    currency: Mapped[str | None] = mapped_column(String)
    published_status: Mapped[str] = mapped_column(String)
    available_for_sale: Mapped[bool] = mapped_column(Boolean)
    source_created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    first_scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    is_currently_listed: Mapped[bool] = mapped_column(Boolean, default=True)
    content_hash: Mapped[str] = mapped_column(String(64))
    variants: Mapped[list["Variant"]] = relationship(cascade="all, delete-orphan")
    images: Mapped[list["Image"]] = relationship(cascade="all, delete-orphan")


class Variant(Base):
    __tablename__ = "variants"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    source_variant_id: Mapped[str] = mapped_column(String, unique=True)
    sku: Mapped[str | None] = mapped_column(String, index=True)
    barcode: Mapped[str | None] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    option1_name: Mapped[str | None] = mapped_column(String); option1_value: Mapped[str | None] = mapped_column(String)
    option2_name: Mapped[str | None] = mapped_column(String); option2_value: Mapped[str | None] = mapped_column(String)
    option3_name: Mapped[str | None] = mapped_column(String); option3_value: Mapped[str | None] = mapped_column(String)
    colour: Mapped[str | None] = mapped_column(String); size: Mapped[str | None] = mapped_column(String)
    price: Mapped[object | None] = mapped_column(Numeric(12, 2)); compare_at_price: Mapped[object | None] = mapped_column(Numeric(12, 2))
    currency: Mapped[str | None] = mapped_column(String); available: Mapped[bool] = mapped_column(Boolean)
    inventory_status: Mapped[str | None] = mapped_column(String); inventory_quantity: Mapped[int | None] = mapped_column(Integer)
    featured_image_url: Mapped[str | None] = mapped_column(String)
    first_scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True)); last_scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    content_hash: Mapped[str] = mapped_column(String(64))


class Image(Base):
    __tablename__ = "images"
    __table_args__ = (UniqueConstraint("product_id", "source_url"), Index("ix_images_checksum", "checksum"))
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    variant_id: Mapped[int | None] = mapped_column(ForeignKey("variants.id"))
    source_image_id: Mapped[str | None] = mapped_column(String); image_position: Mapped[int] = mapped_column(Integer)
    source_url: Mapped[str] = mapped_column(String); highest_resolution_url: Mapped[str] = mapped_column(String)
    local_path: Mapped[str | None] = mapped_column(String); alt_text: Mapped[str | None] = mapped_column(Text)
    width: Mapped[int | None] = mapped_column(Integer); height: Mapped[int | None] = mapped_column(Integer)
    checksum: Mapped[str | None] = mapped_column(String(64)); download_status: Mapped[str] = mapped_column(String)
    first_scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True)); last_scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class CrawlRun(Base):
    __tablename__ = "crawl_runs"
    id: Mapped[int] = mapped_column(primary_key=True); brand: Mapped[str] = mapped_column(String); collection_url: Mapped[str] = mapped_column(String)
    run_type: Mapped[str] = mapped_column(String); status: Mapped[str] = mapped_column(String); started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True)); products_discovered: Mapped[int] = mapped_column(Integer, default=0)
    products_processed: Mapped[int] = mapped_column(Integer, default=0); variants_processed: Mapped[int] = mapped_column(Integer, default=0)
    images_discovered: Mapped[int] = mapped_column(Integer, default=0); images_downloaded: Mapped[int] = mapped_column(Integer, default=0)
    failed_products: Mapped[int] = mapped_column(Integer, default=0); failed_images: Mapped[int] = mapped_column(Integer, default=0); error_summary: Mapped[str | None] = mapped_column(Text)


def engine_for(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    return engine


def upsert_product(session: Session, data: ProductData) -> Product:
    now = datetime.now(timezone.utc)
    product = session.scalar(select(Product).where(Product.product_url == data.product_url))
    if not product and data.source_product_id:
        product = session.scalar(select(Product).where(Product.source_product_id == data.source_product_id))
    fields = data.model_dump(exclude={"variants", "images", "scraped_at"})
    fields["tags"] = ", ".join(data.tags)
    digest = content_hash(data.model_dump(exclude={"scraped_at"}))
    if not product:
        product = Product(first_scraped_at=now, **fields, last_scraped_at=now, last_seen_at=now, is_currently_listed=True, content_hash=digest)
        session.add(product); session.flush()
    else:
        for key, value in fields.items(): setattr(product, key, value)
        product.last_scraped_at = product.last_seen_at = now; product.is_currently_listed = True; product.content_hash = digest
    existing_variants = {v.source_variant_id: v for v in product.variants}
    for item in data.variants:
        values = item.model_dump(); digest_v = content_hash(values); variant = existing_variants.get(item.source_variant_id)
        if variant:
            for key, value in values.items(): setattr(variant, key, value)
            variant.last_scraped_at = now; variant.content_hash = digest_v
        else: product.variants.append(Variant(**values, first_scraped_at=now, last_scraped_at=now, content_hash=digest_v))
    session.flush()
    existing_images = {i.source_url: i for i in product.images}
    variants = {v.source_variant_id: v for v in product.variants}
    for item in data.images:
        values = item.model_dump(exclude={"source_variant_id"}); variant = variants.get(item.source_variant_id or "")
        image = existing_images.get(item.source_url)
        if image:
            for key, value in values.items(): setattr(image, key, value)
            image.variant_id = variant.id if variant else None; image.last_scraped_at = now
        else: product.images.append(Image(**values, variant_id=variant.id if variant else None, first_scraped_at=now, last_scraped_at=now))
    session.commit(); return product
