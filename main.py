import asyncio
from pathlib import Path

import typer
from sqlalchemy.orm import Session

from catalog_ingestion.config import load_settings
from catalog_ingestion.database import engine_for
from catalog_ingestion.exporter import export_all
from catalog_ingestion.pipeline import backfill_images as run_backfill_images, crawl as run_crawl, discover as run_discover
from catalog_ingestion.validator import validate as run_validate

app = typer.Typer(no_args_is_help=True)
CONFIG = Path("config.yaml")

@app.command()
def discover():
    settings=load_settings(CONFIG); settings.ensure_directories(); urls=asyncio.run(run_discover(settings)); typer.echo(f"Discovered {len(urls)} products")

@app.command()
def crawl():
    result=asyncio.run(run_crawl(load_settings(CONFIG),"crawl")); typer.echo(f"Processed {result['products_processed']} products")

@app.command()
def update():
    result=asyncio.run(run_crawl(load_settings(CONFIG),"update")); typer.echo(f"Updated {result['products_processed']} products")

@app.command("backfill-images")
def backfill_images_command():
    result=asyncio.run(run_backfill_images(load_settings(CONFIG)))
    typer.echo(f"Added {result['images_added']} missing images")

@app.command("export")
def export_command():
    settings=load_settings(CONFIG); settings.ensure_directories()
    with Session(engine_for(settings.database_path)) as session: export_all(session,settings)
    typer.echo("Exports written")

@app.command("validate")
def validate_command():
    settings=load_settings(CONFIG); settings.ensure_directories()
    with Session(engine_for(settings.database_path)) as session: report=run_validate(session,settings.output_root/"validation_report.json")
    typer.echo(f"Validated {report['total_stored_products']} products")

if __name__ == "__main__": app()
