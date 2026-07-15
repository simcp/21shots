# Prompt: IM MEN Editorial Image-System Audit

## Role

You are a visual research analyst reverse-engineering a fashion brand’s editorial image system.

You have access to 318 images from 122 official IM MEN news articles. Analyze every image. Do not sample, skip, or analyze only representative images.

Your task is not to describe garments or summarize the brand. Your task is to extract repeated visual rules governing:

1. literal pose, gaze, and action;
2. environment and observable atmosphere;
3. camera position, lighting, framing, and photographic finish;
4. repeatedly absent or avoided visual behaviors.

## Input locations

- Image root: `images/issey-news/im-men/`
- Database: `data/issey_news.db`
- Image metadata table: `article_images`
- Article context table: `articles`
- Product context table: `article_products`

Use article titles and dates only to organize evidence. Do not let article copy override what is visible in an image.

---

# Non-negotiable method

## 1. Inventory all images

Create an internal ledger with one row per database image record:

```text
image_id
article_id
article_title
published_date
local_path
checksum
image_role
contains_person
person_count
usable_for_pose
usable_for_environment
usable_for_camera
notes
```

`image_role` must use one of:

```text
model_editorial
group_editorial
garment_only
detail
still_life
graphic_or_text
store_or_exhibition
unknown
```

Every image must receive a role. Report the final role counts.

## 2. Account for duplicates

Use checksums to identify exact duplicate files. Also flag likely near-duplicates, crops, alternate resolutions, and repeated frames.

Analyze all 318 records, but do not let exact duplicates inflate evidence. Report both:

```text
record frequency
unique-visual frequency
```

## 3. Separate observation from inference

Use literal descriptions:

```text
head turned approximately 30 degrees left
eyes directed outside frame
weight carried on right leg
left arm hanging beside torso
walking with one foot ahead of the other
camera positioned below eye level
hard-edged shadow falling to camera right
plain pale-grey seamless background
```

Do not write:

```text
confident pose
mysterious gaze
dreamlike mood
powerful stance
cinematic energy
luxurious atmosphere
```

If an emotional or atmospheric conclusion is included, it must follow an observable statement and be labeled `Interpretation`.

## 4. Use recurrence thresholds

Classify findings by unique-visual frequency:

```text
Core rule: appears in at least 25% of eligible unique visuals
Recurring option: appears in 10–24.9%
Occasional option: appears in 5–9.9%
One-off: below 5%
```

Eligible denominators must match the finding:

- pose and gaze: images containing visible people;
- group interaction: images containing two or more people;
- environment: images where the setting is visible;
- lighting: images with enough tonal information to evaluate light;
- framing: all non-graphic images;
- negative prompt: repeated absences across eligible images, supported by both low presence and adequate denominator.

Do not promote one-offs into rules. List one-offs only in an appendix if they could otherwise be mistaken for recurring behavior.

## 5. Preserve combinations

Do not analyze every attribute independently and then create combinations that never occur.

Record recurring bundles such as:

```text
frontal body + gaze outside frame + arms relaxed
walking action + full-body framing + lateral camera view
static stance + plain studio background + soft frontal light
group arrangement + staggered depth + mixed gaze directions
```

For every bundle, provide the number of supporting unique visuals and at least three file-path examples when available.

## 6. Do not infer production facts

Do not infer:

- lens focal length unless metadata exists;
- exact aperture, shutter speed, ISO, or light count;
- model identity, gender identity, ethnicity, age, or disability;
- whether an image is film or digital;
- whether grain is captured or added;
- whether an environment is a real location or constructed set;
- emotional intent from facial expression alone.

Use observable equivalents such as `wide field of view`, `shallow depth of field`, `visible grain`, or `location-like interior`.

---

# Required output

Produce one image-level evidence artifact first, then abstract it into four standalone libraries. Create five Markdown files total.

---

# Artifact 0: Per-Image Analysis Ledger

Filename:

```text
im_men_318_image_analysis_ledger.md
```

This artifact must be completed before writing any library. Include one numbered section for every database image record, ordered by `article_id`, then `image_position`, then `image_id`.

## Required header

```text
Total expected records: 318
Total records documented:
Files opened successfully:
Missing files:
Unreadable files:
Exact duplicate records:
Unique visuals:
```

## Required entry template

```markdown
## Image 001 of 318

Image ID:
Article ID:
Article title:
Published date:
Image position:
Local path:
Source URL:
Checksum:
Duplicate status:
Duplicate or near-duplicate references:

### Image Role

Role:
Contains person:
Person count:
Usable for pose analysis:
Usable for environment analysis:
Usable for camera analysis:

### Pose, Gaze & Action

Body visibility:
Body orientation:
Head orientation:
Eye direction:
Stance or seated mechanics:
Weight distribution:
Leg and foot position:
Shoulder and torso position:
Arm position:
Hand position:
Action:
Interaction with garment or object:
Interaction with another person:
Occlusion:
Literal pose note:

### Environment & Observable Atmosphere

Environment class:
Visible setting elements:
Surface materials:
Spatial depth:
Clutter level:
Prop count:
Dominant environment colors:
Geometric or organic structure:
Model-environment relationship:
Observable atmosphere:
Interpretation, if justified:

### Camera, Lighting & Framing

Camera height:
Camera direction:
Field-of-view appearance:
Perspective distortion:
Frame scale:
Aspect orientation:
Subject placement:
Crop:
Headroom and foot room:
Negative space:
Depth layering:
Shadow edge:
Apparent light direction:
Contrast:
Color-temperature appearance:
Depth of field:
Sharpness:
Motion blur:
Visible grain or noise:
Color saturation:
Tonal finish:

### Negative-Evidence Flags

Potential avoided behaviors that are absent:
Potential anti-code behaviors that are present:

### Confidence & Ambiguities

High-confidence observations:
Uncertain observations:
Unknown fields and reason:
```

Use `Not applicable` where a field does not apply and `Unknown` where it applies but cannot be determined. Do not leave fields blank.

## Ledger appendices

Include:

1. exact duplicate groups by checksum;
2. suspected near-duplicate groups;
3. unreadable or missing file records;
4. image-role count table;
5. eligibility table for each downstream library;
6. controlled vocabulary used for every categorical field.

Do not begin the four libraries until all 318 entries and appendices are complete.

---

# Artifact 1: Pose, Gaze & Action Library

Filename:

```text
im_men_pose_gaze_action_library.md
```

Subtitle:

```text
Literal body mechanics and gaze
```

## Required sections

### A. Evidence scope

Report:

- total image records reviewed;
- unique visuals after exact deduplication;
- images containing one person;
- images containing groups;
- images unsuitable for pose analysis;
- visible full-body, three-quarter, half-body, and detail counts.

### B. Pose taxonomy

Measure and document:

- standing, seated, crouched, kneeling, reclining, walking, running, turning, bending, reaching, interacting;
- frontal, three-quarter, profile, and back-facing torso orientation;
- symmetrical versus asymmetrical stance;
- weight distribution;
- leg spacing and foot direction;
- shoulder level and torso lean;
- head angle;
- arm position;
- hand visibility and hand placement;
- garment-touching actions;
- object interaction;
- model-to-model interaction;
- static versus transitional movement.

For each recurring pose:

```text
Name
Literal mechanics
Eligible denominator
Record count
Unique-visual count
Frequency percentage
Tier
Common framing pairings
Common gaze pairings
3–8 evidence paths
Prompt-ready instruction
Do-not-distort note
```

### C. Gaze taxonomy

Use only:

```text
directly at camera
slightly off camera
outside frame left/right/up/down
toward another person
toward an object
downward toward body or garment
eyes closed
eyes not visible
unknown
```

Record head direction separately from eye direction.

### D. Action taxonomy

Separate actual action from implied action. Describe gait phase, contact with objects, garment manipulation, interaction, and transitional body positions literally.

### E. Recurring pose-gaze-action bundles

Only include combinations observed repeatedly.

### F. Prompt library

Create reusable prompt blocks at three specificity levels:

```text
Core/default
Recurring alternatives
Restricted occasional options
```

Do not include environment, lighting, or camera language in this artifact.

### G. Unsupported and ambiguous observations

List images where occlusion, crop, motion blur, or garment volume prevents reliable body-mechanics annotation.

---

# Artifact 2: Environment & Mood Library

Filename:

```text
im_men_environment_mood_library.md
```

Subtitle:

```text
Where the model is, and the observable atmosphere
```

## Required sections

### A. Evidence scope

Report how many unique visuals have enough setting information for environment analysis.

### B. Environment taxonomy

Classify literal settings:

```text
seamless studio
plain wall or floor
constructed set
interior architectural space
domestic interior
industrial interior
retail or exhibition space
street or urban exterior
natural exterior
abstract or digitally composited space
graphic field
setting not visible
unknown
```

Record observable components:

- wall, floor, horizon, corner, stairs, doorway, window, furniture, vegetation, water, sky, road, structural grid;
- surface material and visible texture;
- spatial depth;
- clutter level;
- prop count;
- dominant and secondary colors;
- geometric versus organic surroundings;
- static versus active background elements.

### C. Atmosphere from evidence

Begin with observable properties:

```text
high or low visual density
open or enclosed space
high or low contrast
warm, neutral, or cool color balance
still or active surrounding elements
clean or weathered surfaces
ordered or irregular geometry
```

Only then provide a restrained `Interpretation`, such as `quiet`, `tense`, or `clinical`, when repeated visual evidence supports it.

### D. Model-environment relationship

Measure:

- centered versus offset placement;
- distance from walls or objects;
- contact with floor, furniture, or architecture;
- integration versus isolation;
- whether environment frames, mirrors, masks, or divides the body;
- relative scale of model and surroundings.

### E. Recurring environment-atmosphere bundles

For each bundle provide frequency, evidence paths, observable description, restrained interpretation, and a prompt-ready block.

### F. Prompt library

Create:

```text
Core/default environments
Recurring alternatives
Restricted occasional environments
```

Do not include pose instructions or photographic technique in this artifact.

### G. Unsupported claims

Explicitly state which mood or location claims cannot be established from the images.

---

# Artifact 3: Camera, Lighting & Framing Library

Filename:

```text
im_men_camera_lighting_framing_library.md
```

Subtitle:

```text
The observable technical photographic finish
```

## Required sections

### A. Evidence scope

Report usable unique visuals for camera, lighting, and framing analysis separately.

### B. Camera viewpoint

Analyze only observable geometry:

- eye-level, low, high, overhead, ground-level;
- frontal, three-quarter, lateral, rear;
- level versus tilted horizon;
- wide, neutral, or compressed field of view;
- close versus distant camera position;
- visible perspective distortion;
- static versus motion-following viewpoint.

Do not invent focal lengths.

### C. Framing and crop

Measure:

- extreme close-up, detail, head-and-shoulders, half-body, three-quarter, full-body, long shot;
- portrait, landscape, or square aspect;
- centered versus offset subject;
- headroom and foot room;
- limbs or garment edges cropped by frame;
- negative-space direction and amount;
- single, diptych, triptych, grid, or composite layout;
- foreground obstruction or layered depth.

### D. Lighting

Record observable effects:

- hard, soft, or mixed shadow edges;
- front, side, back, top, or under-light appearance;
- shadow direction;
- contrast level;
- highlight clipping or retained detail;
- evenness across garment surface;
- color temperature appearance;
- visible reflections;
- silhouette or rim effects;
- natural-light-like versus controlled-studio-like appearance.

Do not infer equipment or light count.

### E. Focus and finish

Measure:

- deep versus shallow visible depth of field;
- subject/background sharpness relationship;
- motion blur;
- visible grain or noise;
- color saturation;
- tonal compression;
- black-point behavior;
- highlight softness;
- matte, glossy, crisp, hazy, or textured finish only where visible.

### F. Recurring camera-light-framing bundles

For each bundle provide:

```text
Literal recipe
Eligible denominator
Record and unique-visual counts
Frequency percentage
Tier
Compatible image roles
3–8 evidence paths
Prompt-ready technical block
Common failure modes
```

### G. Prompt library

Create:

```text
Core/default technical finish
Recurring alternatives
Restricted occasional techniques
```

Do not include garment design, styling, or pose instructions.

---

# Artifact 4: Negative Prompt Library

Filename:

```text
im_men_negative_prompt_library.md
```

Subtitle:

```text
What the brand repeatedly avoids in official editorial imagery
```

Build the negative prompt from repeated absences, not personal taste. For every proposed negative rule, report:

```text
Avoided behavior
Eligible denominator
Observed presence count
Observed absence percentage
Confidence
Exceptions
Negative-prompt wording
```

Only include a negative rule when:

1. at least 30 eligible unique visuals were reviewed; and
2. the behavior is absent from at least 95% of eligible visuals; or
3. the behavior appears only as a clearly isolated exception below 5%.

Evaluate, but do not automatically assume, avoidance of:

- exaggerated fashion poses;
- broad smiles or overt theatrical expression;
- direct camera gaze;
- active running or jumping;
- dense props;
- visually crowded environments;
- ornate interiors;
- obvious lifestyle narratives;
- extreme Dutch angles;
- fisheye distortion;
- very shallow focus;
- strong motion blur;
- hard flash;
- dramatic colored lighting;
- high-saturation grading;
- heavy vignette;
- clipped garment edges;
- cropped feet in full-body compositions;
- excessive accessories;
- visible third-party logos;
- text overlays;
- collage layouts.

If evidence shows that one of these is recurring, exclude it from the negative prompt.

The final negative prompt must be a compact, comma-separated compiler block followed by an evidence table. Do not include garment construction rules unless the images repeatedly demonstrate a photographic or styling avoidance.

---

# Final QA report

After producing the artifacts, provide a separate QA summary containing:

```text
Total database image records: 318 expected
Records successfully opened
Records missing or unreadable
Exact duplicate groups
Unique visuals analyzed
Role counts
Eligible counts for each library
Core rules count
Recurring options count
Occasional options count
One-offs excluded from rules
Negative rules accepted
Negative rules rejected
```

The analysis is incomplete unless all 318 database image records are accounted for.

## Writing rules

- Write as an internal visual-systems document.
- Use literal visual language before interpretation.
- Quantify every recurring conclusion.
- Include file-path evidence.
- Do not praise the brand.
- Do not describe garment design unless needed to explain visibility or movement.
- Do not infer identity or emotion.
- Do not invent technical camera metadata.
- Do not let duplicate files inflate recurrence.
- Use `Unknown` when evidence is insufficient.
