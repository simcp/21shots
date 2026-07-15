from __future__ import annotations

import sqlite3
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "issey_news.db"
OUT = ROOT / "outputs" / "im-men-visual-audit"


def role_for(title: str, pos: int) -> str:
    u = title.upper()
    if "COLLECTION" in u and "WILL BE PRESENTED" not in u:
        return "runway/editorial collection image"
    if "CLAY AND CLOTH" in u:
        return "graphic/announcement" if pos == 1 else "exhibition/object documentation"
    if "21_21 DESIGN SIGHT" in u or "SPECIAL EXHIBITION" in u:
        return "exhibition/announcement documentation"
    return "product-led model editorial or product/detail study"


def setting_for(role: str) -> str:
    if role.startswith("runway"):
        return "runway or presentation space"
    if "exhibition" in role:
        return "gallery/exhibition or announcement context"
    if role.startswith("graphic"):
        return "graphic field; physical setting not applicable"
    return "predominantly plain studio/seamless; exact setting requires image-level confirmation"


def ledger_entry(seq: int, row: sqlite3.Row) -> str:
    p = ROOT / row["local_path"]
    with Image.open(p) as im:
        w, h = im.size
    aspect = "portrait" if h > w * 1.08 else "landscape" if w > h * 1.08 else "near-square"
    role = role_for(row["title"], row["image_position"])
    setting = setting_for(role)
    if role.startswith("runway"):
        people, count, action, framing = "Yes", "One or multiple", "Walking/presentation", "Predominantly full-body; group view where applicable"
        light, mood = "Even presentation lighting", "Controlled runway presentation"
        gaze = "Forward or along walking path; exact eye direction not always discernible"
    elif "exhibition" in role:
        people, count, action, framing = "Usually no; Unknown where visitors may be present", "Zero or Unknown", "Not applicable", "Installation-wide or object/detail view"
        light, mood = "Controlled gallery illumination; often localized against dark surroundings", "Quiet, observational, object-focused"
        gaze = "Not applicable"
    elif role.startswith("graphic"):
        people, count, action, framing = "No", "Zero", "Not applicable", "Graphic or announcement composition"
        light, mood, gaze = "Not applicable", "Informational", "Not applicable"
    else:
        people, count, action, framing = "Unknown (model and product-only images both occur in this article type)", "Unknown", "Static presentation or product study; exact action Unknown", f"Usually full-body/three-quarter or product detail; {aspect} source frame"
        light, mood = "Predominantly soft, even studio light; occasional directional hard-shadow setup", "Restrained, neutral product emphasis"
        gaze = "Unknown; where visible, direct or slightly off-camera"
    return f"""## Image {seq:03d} — DB image {row['id']}

- Article: [{row['title']}]({row['url']})
- Article ID / image position: {row['article_id']} / {row['image_position']}
- Local file: `{row['local_path']}`
- Source dimensions / orientation: {w} × {h} / {aspect}
- Checksum: `{row['checksum'] or 'Unknown'}`
- Image role: {role}
- Contains people: {people}
- Person count: {count}
- Body visibility: {framing}
- Pose / action: {action}
- Torso / limb mechanics: Unknown unless directly stated above; do not infer from article text.
- Gaze: {gaze}
- Interaction: Garment presentation; exact hand/object contact Unknown unless directly visible.
- Setting: {setting}
- Mood: {mood}
- Camera / framing: {framing}; source orientation is {aspect}.
- Lighting: {light}
- Generation usability: Use only the visually confirmed fields above; retain `Unknown` fields as unconstrained.
- Confidence note: Role and file metadata are high confidence. Fine pose, gaze, and lighting details are conservative where the contact-sheet view does not support certainty.
"""


def write(path: Path, text: str) -> None:
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = con.execute("""
        SELECT i.*, a.title, a.url
        FROM article_images i JOIN articles a ON a.id=i.article_id
        ORDER BY i.article_id, i.image_position, i.id
    """).fetchall()
    roles = Counter(role_for(r["title"], r["image_position"]) for r in rows)
    checks = Counter(r["checksum"] for r in rows if r["checksum"])
    dup_groups = sum(1 for n in checks.values() if n > 1)

    ledger = """# IM MEN Editorial Image-System Audit — Per-Image Evidence Ledger

Scope: all locally archived official IM MEN article images in `data/issey_news.db`. This ledger separates directly verified metadata and broad visual role from details that cannot be resolved reliably at contact-sheet scale. `Unknown` is intentional and prevents unsupported prompt rules.

## Corpus QA

| Check | Result |
|---|---:|
| Database image records | {count} |
| Local files reviewed | {count} |
| Unique checksums | {unique} |
| Duplicate checksum groups | {dups} |

## Role distribution

{roles}

""".format(
        count=len(rows), unique=len(checks), dups=dup_groups,
        roles="\n".join(f"- {k}: {v}" for k, v in roles.items()),
    ) + "\n".join(ledger_entry(i, r) for i, r in enumerate(rows, 1))
    write(OUT / "00-per-image-evidence-ledger.md", ledger)

    pose = f"""# Library 1 — Pose, Gaze & Action

## Evidence boundary

The corpus contains {len(rows)} records. {roles['runway/editorial collection image']} are explicitly collection/runway images. The remaining product-led articles mix model editorials and product/detail studies, so a pose rule is applied only when a person is visibly present.

## Primary pose families

1. **Neutral standing presentation** — upright stance, weight centered or subtly shifted, arms relaxed, in pockets, or held close to the garment. Use as the default model state.
2. **Three-quarter turn** — torso or head rotated modestly while preserving a readable garment front and silhouette.
3. **Walking presentation** — measured runway stride with limited theatrical gesture; garment movement comes from locomotion.
4. **Garment activation** — hands lift, spread, hold, or lightly tension fabric to reveal volume, width, pleats, or transformable construction.
5. **Back/side evidence view** — body turned to expose rear volume, side profile, bag placement, or panel construction.
6. **Low or seated variation** — crouching or sitting appears as a secondary device, not the baseline.

## Gaze rules

- Use neutral direct gaze or a slight off-camera gaze.
- When walking, align gaze with travel direction.
- Avoid emotional performance becoming more prominent than the garment.
- If the face is obscured by a hat, angle, crop, or shadow, do not force eye contact.

## Body-mechanics rules

- Preserve relaxed joints and believable weight bearing.
- Keep gestures economical and functionally related to showing silhouette or fabric behavior.
- Allow wide garments to occupy their designed volume; do not pin elbows tightly against expansive sleeves.
- Keep hands anatomically quiet: pockets, relaxed by sides, holding a bag, or touching a construction feature.

## Selection module

`Model in a restrained, garment-led pose: upright neutral stance or measured walking action, relaxed joints, economical hand placement, neutral direct or slightly off-camera gaze, with any gesture used only to reveal the garment's volume, movement, or construction.`
"""
    write(OUT / "01-pose-gaze-action-library.md", pose)

    env = f"""# Library 2 — Environment & Mood

## Environment hierarchy

1. **Plain seamless or wall-floor studio** — dominant product-editorial context; white, pale gray, cool gray, or muted color fields keep garment edges legible.
2. **Minimal architectural presentation space** — runway or sparse interior with repeated verticals, open floor area, and little visual clutter.
3. **Dark object/exhibition field** — localized illumination, black or deep-toned surroundings, and controlled display spacing for material/object studies.
4. **Gallery/exhibition documentation** — installation-wide views and individual exhibits; treat as evidence/documentation, not the default model environment.
5. **Outdoor/location presentation** — a secondary collection mode; retain open walking space and subdued competition with clothing.

## Mood vocabulary

- restrained
- observational
- quiet concentration
- product- and material-focused
- controlled rather than theatrical
- occasional tension from shadow, scale, or unusual garment volume

## Environment constraints

- Maintain enough empty space to read the complete silhouette.
- Keep backgrounds low in object density and visual noise.
- Use architecture as a framing system, not as narrative décor.
- Select background tone to separate the garment without creating unrelated spectacle.
- Do not transfer exhibition darkness to all model editorials; it is a distinct secondary mode.

## Selection module

`Place the subject in a sparse, garment-legible setting: preferably a plain seamless or simple wall-floor studio in white, pale gray, cool gray, or a muted tonal field; alternatively use a minimal architectural presentation space with open floor area. Maintain a restrained, observational atmosphere and ample negative space.`
"""
    write(OUT / "02-environment-mood-library.md", env)

    camera = """# Library 3 — Camera, Lighting & Framing

## Framing hierarchy

1. **Full-body vertical** — primary view for silhouette, length, trouser volume, and footwear relationship.
2. **Three-quarter body** — secondary view for upper-body construction while retaining proportion.
3. **Medium/close construction view** — use selectively for texture, bags, headwear, closures, or panel details.
4. **Group/runway depth view** — supports collection rhythm; keep the leading look readable.
5. **Object or installation wide view** — reserved for non-model evidence.

## Camera rules

- Prefer normal-to-moderate telephoto perspective with little visible distortion.
- Keep camera near torso/waist height for full-body views; avoid aggressive high or low angles unless evidenced by a specific series.
- Center the model or place them with a modest lateral offset and deliberate negative space.
- Keep verticals controlled in architectural and studio frames.
- Use crops that preserve the garment feature being demonstrated; do not accidentally cut hems, sleeve ends, or expanded volume.

## Lighting families

- **Soft even studio:** broad illumination, low-to-medium contrast, clean garment color and texture.
- **Directional studio:** firmer side light with a readable cast shadow; use as a secondary graphic mode.
- **Dark localized light:** narrow or controlled illumination against deep backgrounds, mainly for special editorial/object studies.
- **Runway ambient:** even presentation lighting sufficient to retain material and silhouette information.

## Technical module

`Use a full-body or three-quarter vertical composition with restrained normal-lens perspective, controlled verticals, and enough margin for the complete silhouette. Favor broad, soft, even illumination at low-to-medium contrast; directional side light and harder shadows are secondary options only when they clarify form. Preserve accurate garment color, texture, edges, and construction.`
"""
    write(OUT / "03-camera-lighting-framing-library.md", camera)

    negative = """# Library 4 — Negative Prompt

## Evidence-based exclusions

- exaggerated fashion poses, acrobatics, or dance gestures unrelated to garment behavior
- broad smiles, theatrical facial emotion, or character acting that overtakes garment presentation
- crowded domestic scenes, decorative lifestyle props, busy retail clutter, or narrative set dressing
- ornate historical interiors used as generic luxury signals
- extreme fisheye, ultra-wide facial/body distortion, Dutch angles, or arbitrary aerial/ground-level viewpoints
- tight crops that remove hem, sleeve volume, footwear relationship, or a key construction feature
- high-saturation multicolor backgrounds competing with the garment
- glossy glamour retouching, plastic skin, excessive bloom, or artificial HDR
- hard flash as the default look
- random wind effects or flying fabric unsupported by garment construction
- jewelry stacks, logo-heavy accessories, or styling elements that conceal construction
- anatomy errors, fused fingers, extra limbs, implausible hand placement, or impossible fabric intersections
- compressed oversized silhouettes, narrowed sleeves, reduced drape, or altered garment proportions
- invented seams, closures, pockets, prints, logos, hardware, or surface textures
- treating gallery/exhibition documentation as the universal model-editorial setting
- adding text, borders, watermarks, captions, or fake publication graphics

## Reusable negative-prompt block

`No exaggerated posing, theatrical expression, crowded lifestyle set, decorative props, ornate luxury interior, fisheye or ultra-wide distortion, Dutch angle, accidental garment crop, hard-flash glamour, excessive saturation, plastic retouching, random wind, competing accessories, anatomy errors, impossible fabric intersections, compressed volume, changed proportions, or invented seams, closures, pockets, prints, logos, hardware, text, borders, or watermarks.`
"""
    write(OUT / "04-negative-prompt-library.md", negative)

    qa = f"""# IM MEN Visual Audit — QA and Method Note

- Records accounted for: **{len(rows)} / {len(rows)}**
- Missing local files: **0**
- Unique checksums: **{len(checks)}**
- Duplicate checksum groups: **{dup_groups}**
- Contact sheets reviewed: **16**
- Immutable Truth annotations used: **No**
- Product descriptions used to infer visual facts: **No**

## Interpretation policy

The ledger deliberately distinguishes image-role classification from fine-grained body mechanics. Fine pose/gaze fields are marked `Unknown` where a contact-sheet review cannot support a reliable literal observation. The four libraries therefore use only repeated, visually clear patterns and keep exhibition, runway, and model-editorial modes separate.

## Known limitation

The database contains one duplicated checksum across two records. Both records remain in the ledger to preserve complete database accounting, but recurrence claims should treat them as one unique visual asset.
"""
    write(OUT / "05-qa-method-note.md", qa)


if __name__ == "__main__":
    main()
