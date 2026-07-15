import asyncio
import csv
import hashlib
import io
import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit

import httpx
import yaml
from bs4 import BeautifulSoup
from PIL import Image as PILImage


@dataclass
class NewsSettings:
    brand: str; base_url: str; tag_url: str; max_pages: int
    delay_seconds: float; timeout_seconds: float; max_retries: int
    database_path: Path; image_root: Path; raw_root: Path; output_root: Path
    download_images: bool; save_raw_pages: bool; user_agent: str


def load_news_settings(path: Path = Path("issey_news_config.yaml")) -> NewsSettings:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    for key in ("database_path", "image_root", "raw_root", "output_root"): value[key] = Path(value[key])
    return NewsSettings(**value)


def slug(value: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return clean[:100] or "article"


def article_urls(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser"); found = set()
    for link in soup.select('a.news[href*="/blogs/news/"]'):
        url = urljoin(base_url, link.get("href", "")); path = urlsplit(url).path
        if re.fullmatch(r"/blogs/news/[^/]+", path): found.add(url)
    return sorted(found)


def parse_article(html: str, url: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("main#main") or soup
    title_node = main.select_one(".c-news-title h2")
    title = title_node.get_text(" ", strip=True) if title_node else (soup.title.get_text(" ", strip=True) if soup.title else url)
    date_match = re.search(r"\d{4}\.\d{2}\.\d{2}", title)
    published = date_match.group(0).replace(".", "-") if date_match else None
    if date_match: title = title.replace(date_match.group(0), "").replace("| IM MEN", "").strip()
    body = main.select_one("section.c-news-body")
    description_html = str(body) if body else ""
    description_text = body.get_text("\n", strip=True) if body else ""
    products=[]
    if body:
        for heading in body.select("h3"):
            section = heading.find_parent("section") or heading.parent
            search = section.select_one('a[href*="/search?"]') if section else None
            query = parse_qs(urlsplit(search.get("href", "")).query).get("q", [None])[0] if search else None
            products.append({"name":heading.get_text(" ",strip=True),"search_query":query,"description":section.get_text(" ",strip=True) if section else None})
    images=[]; seen=set()
    if body:
        for position,node in enumerate(body.select(".c-news__image img"),1):
            src=node.get("src") or node.get("data-src")
            if not src: continue
            normalized=urljoin(base_url,src)
            if normalized in seen: continue
            seen.add(normalized); images.append({"position":position,"source_url":normalized,"alt_text":node.get("alt")})
    return {"article_id":urlsplit(url).path.rsplit("/",1)[-1],"url":url,"title":title,"published_date":published,"description_html":description_html,"description_text":description_text,"products":products,"images":images}


def init_db(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True,exist_ok=True); c=sqlite3.connect(path)
    c.executescript("""
    PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS articles(id INTEGER PRIMARY KEY,source_article_id TEXT UNIQUE NOT NULL,url TEXT UNIQUE NOT NULL,title TEXT NOT NULL,published_date TEXT,description_html TEXT,description_text TEXT,first_scraped_at TEXT NOT NULL,last_scraped_at TEXT NOT NULL,content_hash TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS article_products(id INTEGER PRIMARY KEY,article_id INTEGER NOT NULL REFERENCES articles(id),name TEXT NOT NULL,search_query TEXT,description TEXT,UNIQUE(article_id,name,search_query));
    CREATE TABLE IF NOT EXISTS article_images(id INTEGER PRIMARY KEY,article_id INTEGER NOT NULL REFERENCES articles(id),image_position INTEGER NOT NULL,source_url TEXT NOT NULL,alt_text TEXT,local_path TEXT,width INTEGER,height INTEGER,checksum TEXT,download_status TEXT NOT NULL,UNIQUE(article_id,source_url));
    """); return c


async def fetch(client:httpx.AsyncClient,url:str,retries:int,delay:float)->httpx.Response:
    for attempt in range(retries+1):
        try:
            r=await client.get(url)
            if r.status_code not in {429,500,502,503,504}: r.raise_for_status(); return r
        except httpx.HTTPError:
            if attempt==retries: raise
        await asyncio.sleep(min(60,delay*2**attempt))
    raise RuntimeError(url)


async def download_image(client, image:dict, folder:Path, settings:NewsSettings)->dict:
    try:
        r=await fetch(client,image["source_url"],settings.max_retries,settings.delay_seconds)
        if not r.headers.get("content-type","").startswith("image/"): raise ValueError("non-image response")
        parsed=PILImage.open(io.BytesIO(r.content)); parsed.verify(); ext=(parsed.format or "JPEG").lower().replace("jpeg","jpg")
        target=folder/f'{image["position"]:02d}.{ext}'; digest=hashlib.sha256(r.content).hexdigest()
        if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest()!=digest:
            tmp=target.with_suffix(target.suffix+".tmp"); tmp.write_bytes(r.content); tmp.replace(target)
        image.update(local_path=target.as_posix(),width=parsed.width,height=parsed.height,checksum=digest,download_status="downloaded")
    except Exception as exc: image.update(download_status="failed",error=str(exc))
    return image


def save_article(c:sqlite3.Connection,a:dict)->None:
    now=datetime.now(timezone.utc).isoformat(); digest=hashlib.sha256(json.dumps(a,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    c.execute("""INSERT INTO articles(source_article_id,url,title,published_date,description_html,description_text,first_scraped_at,last_scraped_at,content_hash) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET title=excluded.title,published_date=excluded.published_date,description_html=excluded.description_html,description_text=excluded.description_text,last_scraped_at=excluded.last_scraped_at,content_hash=excluded.content_hash""",(a["article_id"],a["url"],a["title"],a["published_date"],a["description_html"],a["description_text"],now,now,digest))
    article_id=c.execute("select id from articles where url=?",(a["url"],)).fetchone()[0]
    for p in a["products"]: c.execute("INSERT OR REPLACE INTO article_products(article_id,name,search_query,description) VALUES(?,?,?,?)",(article_id,p["name"],p["search_query"],p["description"]))
    for i in a["images"]: c.execute("""INSERT INTO article_images(article_id,image_position,source_url,alt_text,local_path,width,height,checksum,download_status) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(article_id,source_url) DO UPDATE SET image_position=excluded.image_position,alt_text=excluded.alt_text,local_path=excluded.local_path,width=excluded.width,height=excluded.height,checksum=excluded.checksum,download_status=excluded.download_status""",(article_id,i["position"],i["source_url"],i.get("alt_text"),i.get("local_path"),i.get("width"),i.get("height"),i.get("checksum"),i.get("download_status","pending")))
    c.commit()


def export_news(c:sqlite3.Connection, root:Path)->None:
    root.mkdir(parents=True,exist_ok=True)
    for name,query in {"articles":"select * from articles order by published_date desc","products":"select p.*,a.url article_url from article_products p join articles a on a.id=p.article_id","images":"select i.*,a.url article_url from article_images i join articles a on a.id=i.article_id"}.items():
        cur=c.execute(query); headers=[x[0] for x in cur.description]
        with (root/f"{name}.csv").open("w",newline="",encoding="utf-8-sig") as f: w=csv.writer(f); w.writerow(headers); w.writerows(cur)


async def crawl_news(settings:NewsSettings)->dict:
    for p in (settings.image_root,settings.raw_root,settings.output_root): p.mkdir(parents=True,exist_ok=True)
    client=httpx.AsyncClient(timeout=settings.timeout_seconds,follow_redirects=True,headers={"User-Agent":settings.user_agent}); urls=set()
    try:
        for page in range(1,settings.max_pages+1):
            url=settings.tag_url if page==1 else f"{settings.tag_url}?page={page}"; print(f"[page {page}/{settings.max_pages}] {url}",flush=True)
            r=await fetch(client,url,settings.max_retries,settings.delay_seconds); html=r.text
            if settings.save_raw_pages: (settings.raw_root/f"index-{page:02d}.html").write_text(html,encoding="utf-8")
            urls.update(article_urls(html,settings.base_url)); await asyncio.sleep(settings.delay_seconds)
        c=init_db(settings.database_path); failed=[]; image_count=0
        for pos,url in enumerate(sorted(urls),1):
            print(f"[article {pos}/{len(urls)}] {url}",flush=True)
            try:
                aid=urlsplit(url).path.rsplit("/",1)[-1]; r=await fetch(client,url,settings.max_retries,settings.delay_seconds); html=r.text
                if settings.save_raw_pages: (settings.raw_root/f"article-{aid}.html").write_text(html,encoding="utf-8")
                article=parse_article(html,url,settings.base_url); folder=settings.image_root/f"{aid}-{slug(article['title'])}"; folder.mkdir(parents=True,exist_ok=True)
                if settings.download_images:
                    article["images"]=[await download_image(client,i,folder,settings) for i in article["images"]]
                image_count+=len(article["images"]); save_article(c,article); await asyncio.sleep(settings.delay_seconds)
            except Exception as exc: failed.append({"url":url,"error":str(exc)})
        export_news(c,settings.output_root); result={"pages_crawled":settings.max_pages,"articles_discovered":len(urls),"images_discovered":image_count,"failed_articles":failed}
        (settings.output_root/"manifest.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8"); c.close(); return result
    finally: await client.aclose()
