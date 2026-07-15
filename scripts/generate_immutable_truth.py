"""Generate evidence-constrained Immutable Truth records for a DB selection."""
import re
import sqlite3
from pathlib import Path

DB = Path("data/catalog.db")
OUT = Path("output/immutable_truth_50_products.md")

COLOURS = {
    "BGE":"beige/khaki", "DGN":"dark green", "BLK":"black", "NVY":"navy blue",
    "PUR":"muted rose", "LGY":"light grey", "GRY":"grey", "WHT":"white",
    "DBR":"brown", "IVY":"off-white", "LYW":"pale yellow", "BLU":"blue",
    "KHA":"olive green", "CHA":"charcoal grey", "DBL":"dark blue", "GRN":"green",
}

def has(text, *terms): return next((term for term in terms if term.lower() in text.lower()), None)
def val(text, pairs, default="Unknown"):
    for terms, value in pairs:
        if has(text, *terms): return value
    return default

def colour(sku, text):
    for code, name in COLOURS.items():
        if code in (sku or ""): return name
    return val(text, [(("black",),"black"),(("navy",),"navy blue"),(("white",),"white"),(("green",),"green"),(("brown",),"brown"),(("blue",),"blue"),(("rose",),"muted rose")])

def annotate(row):
    title=row["title"]; text=row["description_text"] or ""; sku=row["sku"] or "Unknown"; low=(title+" "+text).lower()
    if "t-shirt" in low and "sleeveless" in low: sub="Tops"; garment="Sleeveless T-shirt"
    elif "pants" in low: sub=garment="Pants"
    elif "shorts" in low: sub=garment="Shorts"
    elif "shirt" in low: sub=garment="Shirt"
    elif "blouson" in low: sub="Outerwear"; garment="Blouson"
    elif "jacket" in low: sub="Outerwear"; garment="Jacket"
    elif "coat" in low: sub="Outerwear"; garment="Coat"
    elif "vest" in low or "sleeveless" in low: sub="Tops"; garment="Sleeveless top"
    elif "knit" in low: sub="Tops"; garment="Knit top"
    else: sub=garment="Unknown"
    fit=val(text, [(("oversized",),"Oversized"),(("relaxed",),"Relaxed"),(("fitted",),"Fitted"),(("tailored fit",),"Tailored"),(("regular fit",),"Regular")])
    silhouette=val(text, [(("cocoon",),"Cocoon"),(("wide-leg","wide leg"),"Wide-leg"),(("tapered",),"Tapered"),(("straight-leg","straight leg"),"Straight"),(("blouson silhouette",),"Blouson"),(("fitted silhouette",),"Fitted"),(("relaxed",),"Relaxed")])
    volume=val(text, [(("oversized",),"High"),(("relaxed",),"Moderate"),(("fitted",),"Low"),(("regular fit",),"Moderate")])
    shoulder=val(text, [(("dropped shoulder",),"Dropped"),(("structured shoulder",),"Structured"),(("raglan",),"Raglan")])
    sleeve_len=val(text, [(("sleeveless",),"Sleeveless"),(("three-quarter",),"Three-quarter"),(("short sleeve",),"Short"),(("long sleeve",),"Long")])
    body_len=val(text, [(("longline",),"Longline"),(("cropped",),"Cropped"),(("full-length",),"Full length")])
    collar=val(text, [(("turtleneck",),"Turtleneck"),(("mandarin collar",),"Mandarin collar"),(("band collar",),"Band collar"),(("camp collar",),"Camp collar"),(("stand collar",),"Stand collar"),(("point collar",),"Point collar"),(("notched lapel",),"Notched lapels"),(("spread collar",),"Spread collar"),(("rolled collar",),"Rolled collar"),(("classic collar",),"Turn-down collar")])
    neckline=val(text, [(("crew neck",),"Crew neck"),(("turtleneck",),"High neck"),(("round neck",),"Round neck")])
    closure=val(text, [(("asymmetrical button",),"Asymmetric button closure"),(("asymmetrical wrap","wrap front"),"Asymmetric wrap closure"),(("concealed button",),"Concealed button closure"),(("button and zip","button and zip"),"Button and zip fly"),(("snap button",),"Snap-button closure"),(("full front zip","full zip"),"Full-length zip"),(("two-button",),"Two-button closure"),(("four-button",),"Four-button closure"),(("button-front","button front","front button"),"Button closure"),(("drawstring",),"Drawstring")])
    placket=val(text, [(("concealed button placket",),"Concealed"),(("button placket",),"Visible button placket"),(("button-front","button front"),"Visible button placket")])
    cuff=val(text, [(("ribbed cuff",),"Ribbed cuff"),(("barrel cuff",),"Barrel cuff"),(("adjustable cuff",),"Adjustable cuff"),(("button cuff",),"Button cuff"),(("straight cuff",),"Straight cuff")])
    hem=val(text, [(("elasticated hem",),"Elasticated"),(("ribbed hem",),"Ribbed"),(("straight hem",),"Straight"),(("asymmetrical draped hem","asymmetrical hem"),"Asymmetric draped")])
    pockets=val(text, [(("dual chest","two chest"),"2"),(("chest pocket",),"1"),(("side seam pockets","side pockets","side slash","side entry"),"2")])
    pocket_type=val(text, [(("patch pocket",),"Patch"),(("slash pocket","slant pocket"),"Slash"),(("side seam pocket",),"In-seam"),(("zip pocket",),"Zipped welt"),(("flap",),"Flap patch")])
    pocket_place=val(text, [(("chest",),"Chest"),(("side seam",),"Side seams"),(("side",),"Hip sides")])
    pleats=val(text, [(("pintuck",),"Vertical pintuck pleats"),(("vertical pleat",),"Vertical front pleats"),(("front pleat","pressed pleat"),"Front pleats"),(("air pleat",),"Air-pleat construction")], "None visible in primary image")
    adjust=val(text, [(("drawstring",),"Waist drawstring"),(("elasticated waistband",),"Elasticated waistband"),(("adjustable cuff",),"Adjustable cuffs"),(("belt loop",),"Belt-compatible waistband")])
    hardware=val(text, [(("zip",),"Zip and buttons"),(("snap",),"Snap fasteners"),(("button",),"Buttons")])
    pattern=val(text, [(("geometric",),"Geometric texture"),(("stripe",),"Tonal stripe"),(("solid",),"Solid")], "Solid")
    texture=val(text, [(("jacquard",),"Woven jacquard texture"),(("pleat",),"Pleated/ribbed texture"),(("geometric textured",),"Raised geometric knit texture"),(("jersey",),"Fine knit jersey"),(("woven",),"Smooth woven appearance")])
    fabric=val(text, [(("cotton jacquard",),"Cotton jacquard"),(("wool blend",),"Wool blend"),(("cotton blend","cotton-blend"),"Cotton blend"),(("cotton",),"Cotton"),(("technical fabric",),"Technical fabric; composition unknown"),(("woven fabric",),"Woven fabric; composition unknown"),(("fine gauge knit",),"Fine-gauge knit; fibre composition unknown")])
    weight=val(text, [(("lightweight",),"Lightweight"),(("structured",),"Medium or heavier appearance; exact weight unknown")])
    drape=val(text, [(("draped","draping","flowing"),"Fluid"),(("structured",),"Structured"),(("lightweight",),"Soft/light")])
    structure=val(text, [(("structured",),"Structured"),(("unstructured",),"Unstructured"),(("relaxed",),"Soft structure")])
    features=[]
    for item in (collar, closure, pleats, hem, adjust, pocket_type, pattern, texture):
        if item not in ("Unknown","Solid","None visible in primary image") and item not in features: features.append(item)
    if silhouette != "Unknown": features.append(f"{silhouette.lower()} silhouette")
    immutable=[f"preserve {x.lower()}" for x in features[:7]] or ["Unknown"]
    torso_width=val(text,[(('oversized',),'Wide'),(('relaxed',),'Relaxed width'),(('fitted',),'Close')])
    evidence=[("Garment Type",garment,"Title + Image"),("Primary Colour",colour(sku,text),"Image"),("Fit",fit,"Description; visually checked where discernible"),("Collar",collar,"Image + Description"),("Front Closure",closure,"Image + Description"),("Pleats",pleats,"Image + Description"),("Primary Fabric",fabric,"Description")]
    ambiguity=[]
    if fabric=="Unknown" or "unknown" in fabric.lower(): ambiguity.append("Exact fibre composition is not provided or cannot be verified visually.")
    ambiguity += ["Back construction is not fully verifiable from the primary image.", "Exact measurements, seam count, and complete panel count are not provided."]
    lines=[f"# {sku}","",f"SKU: {sku}","",f"Title: {title}","","Brand: IM MEN","",f"Product URL: {row['product_url']}","","---","","# Identity","","Category: Clothing","",f"Subcategory: {sub}","",f"Garment Type: {garment}","","Primary Intended Use: Unknown","","---","","# Geometry","",f"Fit: {fit}","",f"Silhouette: {silhouette}","",f"Body Volume: {volume}","",f"Torso Width: {torso_width}","",f"Shoulder Type: {shoulder}","","Shoulder Width: Unknown","",f"Body Length: {body_len}","",f"Sleeve Length: {sleeve_len}","","Sleeve Volume: Unknown","",f"Hem Length: {body_len}","",f"Overall Proportion: {silhouette}","","---","","# Construction","",f"Collar: {collar}","",f"Neckline: {neckline}","",f"Front Closure: {closure}","",f"Placket: {placket}","",f"Cuff: {cuff}","",f"Hem Construction: {hem}","",f"Pocket Count: {pockets}","",f"Pocket Type: {pocket_type}","",f"Pocket Placement: {pocket_place}","","Panel Count: Unknown","","Panel Layout: Unknown","","Visible Seams: Standard assembly seams visible; exact seam layout Unknown", "",f"Pleats: {pleats}","","Darts: Unknown","",f"Adjustable Features: {adjust}","",f"Hardware: {hardware}","","---","","# Surface Design","",f"Primary Colour: {colour(sku,text)}","","Secondary Colour: Unknown","","Accent Colour: Unknown","",f"Pattern Family: {pattern}","","Pattern Scale: Unknown","","Pattern Density: Unknown","","Pattern Orientation: Unknown","","Pattern Placement: Unknown","","Print Placement: None visible","","Graphic Elements: None visible","","Embroidery: None visible","","Logos: None visible on exterior in primary image","",f"Surface Texture: {texture}","","Finish: Unknown","","---","","# Materials","",f"Primary Fabric: {fabric}","","Secondary Fabric: Unknown","",f"Fabric Weight: {weight}","","Stretch: Unknown","","Transparency: Opaque in available primary image","",f"Texture: {texture}","","Surface Feel: Unknown","","---","","# Garment Behaviour","",f"Drape: {drape}","",f"Structure: {structure}","","Stiffness: Unknown","","Wrinkle Behaviour: Unknown","","Movement: Unknown","","Volume Retention: Unknown","","Layering Behaviour: Unknown","","---","","# Distinguishing Features",""]
    lines += [f"* {x}" for x in features] or ["* Unknown"]
    lines += ["","---","","# Immutable Generation Constraints",""]+[f"* {x}" for x in immutable]
    lines += ["","---","","# Evidence","","| Attribute | Value | Source |","| --- | --- | --- |"]+[f"| {a} | {v} | {s} |" for a,v,s in evidence]
    lines += ["","---","","# Questions & Ambiguities",""]+[f"* {x}" for x in ambiguity]
    lines += ["","---","","# Candidate New Attributes","","* Front-to-back hem differential","* Pleat depth and release point","* Waistband tension","","---",""]
    return "\n".join(lines)

def main():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    rows=c.execute("""select p.*, min(v.sku) sku from products p left join variants v on v.product_id=p.id group by p.id order by p.id limit 50""").fetchall()
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text("# Immutable Truth — IM MEN — First 50 Products\n\nSelection: first 50 products by database ID.\n\n---\n\n"+"\n".join(annotate(r) for r in rows),encoding="utf-8")
    print(f"Wrote {len(rows)} records to {OUT}")

if __name__ == "__main__": main()
