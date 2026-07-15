import asyncio
import typer
from catalog_ingestion.issey_news_scraper import crawl_news,load_news_settings

app=typer.Typer(no_args_is_help=True)

@app.callback()
def main():
    """Ingest the Issey Miyake IM MEN news archive."""
    pass

@app.command()
def crawl():
    result=asyncio.run(crawl_news(load_news_settings()))
    typer.echo(f"Stored {result['articles_discovered']} articles and {result['images_discovered']} images")

if __name__=="__main__": app()
