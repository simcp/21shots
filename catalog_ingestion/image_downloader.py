import hashlib
import io
import json
from pathlib import Path

from PIL import Image as PILImage

from .models import ProductData
from .fetcher import Fetcher
from .utils import atomic_json


async def download_product_images(product: ProductData, root: Path, brand_slug: str, fetcher: Fetcher) -> int:
    folder = root / brand_slug / product.handle; folder.mkdir(parents=True, exist_ok=True); manifest = []; downloaded = 0
    for image in product.images:
        try:
            response = await fetcher.get(image.highest_resolution_url)
            if not response.headers.get("content-type", "").startswith("image/"): raise ValueError("non-image MIME type")
            content = response.content; parsed = PILImage.open(io.BytesIO(content)); parsed.verify()
            ext = (parsed.format or "JPEG").lower().replace("jpeg", "jpg"); target = folder / f"{image.image_position:02d}.{ext}"
            checksum = hashlib.sha256(content).hexdigest()
            if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != checksum:
                tmp = target.with_suffix(target.suffix + ".tmp"); tmp.write_bytes(content); tmp.replace(target); downloaded += 1
            image.local_path = target.as_posix(); image.checksum = checksum; image.download_status = "downloaded"
            image.width, image.height = parsed.size
        except Exception:
            image.download_status = "failed"
        manifest.append({"position": image.image_position, "source_url": image.source_url, "local_path": image.local_path, "checksum": image.checksum, "width": image.width, "height": image.height, "download_status": image.download_status})
    atomic_json(folder / "image_manifest.json", {"product_handle": product.handle, "images": manifest})
    return downloaded
