import hashlib
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit


def normalize_product_url(url: str, base_url: str) -> str:
    absolute = urljoin(base_url, url)
    parts = urlsplit(absolute)
    path = re.sub(r"/+", "/", parts.path).rstrip("/")
    keep = [(k, v) for k, v in parse_qsl(parts.query) if k in {"variant"}]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(keep), ""))


def normalize_image_url(url: str, base_url: str) -> str:
    absolute = urljoin(base_url, url.replace("\\/", "/"))
    if absolute.startswith("http:"):
        absolute = "https:" + absolute[5:]
    parts = urlsplit(absolute)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k.lower() not in {"width", "height", "crop", "format", "quality"}]
    path = re.sub(r"_(?:pico|icon|thumb|small|compact|medium|large|grande|original|master|\d+x\d*|x\d+)(?=\.[^.]+$)", "", parts.path)
    return urlunsplit((parts.scheme, parts.netloc, path, urlencode(query), ""))


def parse_price(value: object) -> Decimal | None:
    if value in (None, ""):
        return None
    text = re.sub(r"[^0-9.\-]", "", str(value))
    try:
        result = Decimal(text)
        if isinstance(value, int) and result >= 100:
            return result / 100
        return result
    except InvalidOperation:
        return None


def content_hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, default=str, ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


def atomic_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, default=str, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
