import json
from pathlib import Path
from sqlalchemy.orm import Session

from catalog_ingestion.collection_crawler import extract_next_page, extract_product_urls
from catalog_ingestion.database import Product, engine_for, upsert_product
from catalog_ingestion.models import ProductData, VariantData
from catalog_ingestion.product_parser import parse_product
from catalog_ingestion.utils import normalize_image_url, normalize_product_url, parse_price

def test_collection_parsing():
    html='<a href="/products/a?utm_source=x">A</a><a href="/products/a">A</a><script>{"handle":"b-2"}</script><link rel="next" href="?page=2">'
    assert extract_product_urls(html,"https://club21.com/collections/x","https://club21.com") == ["https://club21.com/products/a", "https://club21.com/products/b-2"]
    assert extract_next_page(html,"https://club21.com/collections/x","https://club21.com/collections/x").endswith("page=2")

def test_normalization_and_price():
    assert normalize_product_url("/products/a?utm=x&variant=2","https://x.test") == "https://x.test/products/a?variant=2"
    assert "width=" not in normalize_image_url("//cdn.test/a_300x.jpg?width=300","https://x.test")
    assert str(parse_price(1299)) == "12.99"

def test_structured_product_parser():
    payload={"id":1,"handle":"shirt","title":"Shirt","vendor":"Maker","options":[{"name":"Size"}],"variants":[{"id":2,"sku":None,"title":"S","options":["S"],"price":12900,"available":True}],"images":[{"id":3,"src":"//cdn.test/shirt_300x.jpg"}]}
    html=f'<html><head><link rel="canonical" href="https://club21.com/products/shirt"></head><body><script type="application/json">{json.dumps(payload)}</script></body></html>'
    product=parse_product(html,"https://club21.com/products/shirt","IM MEN","im-men","https://club21.com")
    assert product.variants[0].sku is None and product.variants[0].size == "S" and product.images[0].highest_resolution_url.endswith("shirt.jpg")

def test_database_upsert(tmp_path: Path):
    engine=engine_for(tmp_path/"catalog.db"); data=ProductData(source_product_id="1",handle="a",title="A",brand="B",collection="c",product_url="https://x/products/a",variants=[VariantData(source_variant_id="2",price="10")])
    with Session(engine) as session: upsert_product(session,data); data.title="Changed"; upsert_product(session,data); assert session.query(Product).count()==1; assert session.query(Product).one().title=="Changed"
