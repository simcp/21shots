from catalog_ingestion.issey_news_scraper import article_urls,parse_article

def test_article_urls_are_scoped():
    html='<a class="news" href="/blogs/news/123">A</a><a href="/blogs/news/tagged/im-men">tag</a>'
    assert article_urls(html,"https://www.isseymiyake.com")==["https://www.isseymiyake.com/blogs/news/123"]

def test_article_parser():
    html='''<main id="main"><section class="c-news-title"><h2><span>2026.07.10 | IM MEN</span>Item</h2></section><section class="c-news-body"><section><div class="c-news__image"><img src="//cdn.test/a.jpg" alt="A"></div></section><section><h3>FLUENT</h3><p>Objective description.</p><a href="/search?q=FLUENT+LA63104">shop</a></section></section></main>'''
    result=parse_article(html,"https://www.isseymiyake.com/blogs/news/123","https://www.isseymiyake.com")
    assert result["published_date"]=="2026-07-10" and result["products"][0]["name"]=="FLUENT" and len(result["images"])==1
