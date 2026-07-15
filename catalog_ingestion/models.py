from datetime import datetime, timezone
from decimal import Decimal

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class VariantData(BaseModel):
    source_variant_id: str
    sku: str | None = None
    barcode: str | None = None
    title: str = "Default Title"
    option1_name: str | None = None
    option1_value: str | None = None
    option2_name: str | None = None
    option2_value: str | None = None
    option3_name: str | None = None
    option3_value: str | None = None
    colour: str | None = None
    size: str | None = None
    price: Decimal | None = None
    compare_at_price: Decimal | None = None
    currency: str | None = None
    available: bool = False
    inventory_status: str | None = None
    inventory_quantity: int | None = None
    featured_image_url: str | None = None


class ImageData(BaseModel):
    source_image_id: str | None = None
    source_variant_id: str | None = None
    image_position: int
    source_url: str
    highest_resolution_url: str
    alt_text: str | None = None
    width: int | None = None
    height: int | None = None
    local_path: str | None = None
    checksum: str | None = None
    download_status: str = "pending"


class ProductData(BaseModel):
    source_product_id: str | None = None
    handle: str
    title: str
    vendor: str | None = None
    brand: str
    product_type: str | None = None
    category: str | None = None
    collection: str
    product_url: str
    canonical_url: str | None = None
    description_html: str | None = None
    description_text: str | None = None
    tags: list[str] = Field(default_factory=list)
    currency: str | None = None
    published_status: str = "active"
    available_for_sale: bool = False
    source_created_at: datetime | None = None
    source_updated_at: datetime | None = None
    scraped_at: datetime = Field(default_factory=utcnow)
    variants: list[VariantData] = Field(default_factory=list)
    images: list[ImageData] = Field(default_factory=list)
