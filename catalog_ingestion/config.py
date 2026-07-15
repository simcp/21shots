from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator


class Settings(BaseModel):
    brand: str
    brand_slug: str
    collection_url: str
    base_url: str
    delay_seconds: float = Field(default=2, ge=0)
    request_timeout_seconds: float = Field(default=30, gt=0)
    max_retries: int = Field(default=5, ge=0)
    max_concurrency: int = Field(default=2, ge=1)
    headless: bool = True
    download_images: bool = True
    save_raw_pages: bool = True
    database_path: Path = Path("data/catalog.db")
    image_root: Path = Path("images")
    output_root: Path = Path("output")
    raw_root: Path = Path("raw")
    log_root: Path = Path("logs")
    shopify_image_source: Literal["remote", "custom_base_url"] = "remote"
    custom_image_base_url: str | None = None
    user_agent: str = "PublicCatalogIngestion/1.0"

    @model_validator(mode="after")
    def validate_image_source(self) -> "Settings":
        if self.shopify_image_source == "custom_base_url" and not self.custom_image_base_url:
            raise ValueError("custom_image_base_url is required for custom_base_url")
        return self

    def ensure_directories(self) -> None:
        for path in (self.database_path.parent, self.image_root, self.output_root, self.raw_root, self.log_root):
            path.mkdir(parents=True, exist_ok=True)


def load_settings(path: Path = Path("config.yaml")) -> Settings:
    return Settings.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
