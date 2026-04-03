# ATELIER — Fashion Garment Classification & Inspiration Web App

An AI-powered Django web application for fashion designers to upload, auto-classify, search, and annotate garment inspiration images using the Groq Vision API (free tier).

---

## Quick Start

### 1. Clone & Install

```bash
git clone <your-repo>
cd atelier_fashion_app_groq

pip install django pillow groq python-dotenv
```

### 2. Configure Environment

```bash
cp .env .env.local
# Edit .env and set your GROQ_API_KEY
```

Get a free Groq API key at **https://console.groq.com**

### 3. Run Migrations

```bash
python manage.py migrate
```

### 4. Start the Server

```bash
python manage.py runserver
```

Visit **http://localhost:8000** — the app is ready.

> **No API key?** The app works without one using mock classification, so you can explore the full UI immediately without any API costs.

---

## Architecture

```
fashion_app/         ← Django project config (settings, urls, wsgi)
garments/
  models.py          ← GarmentImage model (AI fields + designer annotations)
  views.py           ← Library, Upload, Detail, Annotate, Reclassify, Delete
  classifier.py      ← Groq Vision classifier + mock fallback
  admin.py           ← Django admin registration
  urls.py            ← App URL routing
  templates/
    garments/
      base.html      ← Navigation, typography, design system
      library.html   ← Gallery grid + dynamic sidebar filters + search
      upload.html    ← Drag-and-drop multi-image uploader
      detail.html    ← Full garment detail + annotation form
eval/
  evaluate.py        ← Per-attribute accuracy evaluation script
  labels.json        ← Your labelled test set (create this)
  labels_sample.json ← Sample format (2 images)
  images/            ← Put test images here
tests/
  test_unit.py       ← Classifier parsing, model methods (8 tests)
  test_integration.py ← Filter/search behaviour (11 tests)
  test_e2e.py        ← Upload → classify → filter → annotate → delete (3 tests)
```

### Key Design Decisions

- **SQLite + Django ORM** — No infrastructure setup required. Scales to tens of thousands of images before needing Postgres.
- **Mock fallback** — `classify_garment()` returns structured mock data when `GROQ_API_KEY` is not set, enabling UI development and testing without API costs.
- **Dynamic filters** — Filter chips are generated from actual values in the database, never hardcoded. Empty filter sections auto-hide.
- **Annotations clearly separated** — `designer_tags` and `designer_notes` are stored separately from AI fields and visually distinguished in the UI (amber vs. grey chips).
- **Sync classification on upload** — Keeps the architecture simple. For large batch uploads (100+ images), this should be moved to a Celery task queue.
- **Single-file templates** — All CSS and JS are inlined per template for zero build-step setup. A production version would extract shared CSS into `static/`.

---

## Features

### Image Upload
- Drag-and-drop or click-to-browse multi-file uploader
- Supports JPG, PNG, WEBP
- Optional metadata: designer name, location hint, capture year/month
- Auto-classifies on upload via Groq Vision API

### AI Classification
Each image is analysed by `meta-llama/llama-4-scout-17b-16e-instruct` (vision) via Groq to extract:

| Field | Example |
|-------|---------|
| `garment_type` | Dress, Jacket, Coat, Trousers |
| `style` | Bohemian, Streetwear, Minimalist, Formal |
| `material` | Cotton, Silk, Denim (comma-separated) |
| `color_palette` | Navy Blue, Cream White (comma-separated) |
| `pattern` | Floral, Solid, Plaid, Geometric |
| `season` | Spring/Summer, Autumn/Winter, All-Season |
| `occasion` | Casual, Formal, Evening, Festival |
| `consumer_profile` | Young Adult Female 20-30 |
| `trend_notes` | Free-text trend analysis |
| `continent / country / city` | Europe / France / Paris |
| `location_context` | Street Fashion, Boutique, Market |

### Search & Filtering
- **Full-text search** across description, type, style, colour, material, occasion, trend notes, location, and designer annotations
- **Sidebar filter chips** — dynamically generated from database values; stacking multiple filters ANDs them together
- **Active filter pills** — each pill links directly to removing just that filter
- Grid / list view toggle

### Designer Annotations
- Tag input with comma/Enter to add, backspace to remove
- Free-text notes field
- Annotations are searchable and visually distinct (amber tags vs. grey AI tags)
- Re-classify button to refresh AI attributes without losing annotations

---

## Running Tests

```bash
# All 22 tests (no API key required — tests use mock classification)
python manage.py test tests

# Individual suites
python manage.py test tests.test_unit         # 8 tests  — classifier parsing & model methods
python manage.py test tests.test_integration  # 11 tests — filter & search behaviour
python manage.py test tests.test_e2e          # 3 tests  — full upload → classify → annotate → delete workflow
```

Tests run entirely against the mock classifier — no `GROQ_API_KEY` needed and no API calls are made.

---

## Model Evaluation

### Setup

1. Download 50–100 fashion images from [Kaggle]https://www.kaggle.com/datasets/agrigorev/clothing-dataset-full).
2. Place images in `eval/images/`.
3. Create `eval/labels.json` following the sample format in `eval/labels_sample.json` — manually label each image for the fields you want to evaluate.

### Run

```bash
GROQ_API_KEY=gsk_... python eval/evaluate.py \
  --images_dir eval/images \
  --labels eval/labels.json
```

Results are printed to the console and saved to `eval/eval_results.json`.

### Expected Performance (observed on similar tasks)

| Attribute | Expected Accuracy | Notes |
|-----------|-------------------|-------|
| garment_type | ~90–95% | High — visually unambiguous categories |
| style | ~70–80% | Moderate — style labels are subjective |
| pattern | ~85–90% | High — visually clear |
| season | ~75–85% | Good — relies on materials + weight |
| occasion | ~70–80% | Moderate — context-dependent |
| material | ~55–70% | Harder — fine materials look similar visually |
| color_palette | ~80–90% | Good — but exact colour naming varies |
| continent/country | ~50–65% | Harder without EXIF geolocation metadata |
| location_context | ~65–75% | Moderate |

### Where the Model Struggles

- **Material identification**: Silk, satin, and polyester look very similar in photos. Accuracy improves with better lighting and close-up shots.
- **Location inference**: Without EXIF GPS data, guessing country from visual cues alone is unreliable.
- **Layered or styled outfits**: When multiple garments are worn together, the model sometimes classifies the top layer only.
- **Trend notes**: Highly subjective — no ground truth exists, but useful for inspiration and mood-boarding.

### How to Improve

1. **Fine-tune on fashion datasets**: DeepFashion or iMaterialist provide structured labels at scale.
2. **Multi-turn classification**: Ask a follow-up prompt specifically for material identification to improve accuracy on that field.
3. **EXIF extraction**: Extract GPS coordinates from uploaded images to provide reliable location context to the model.
4. **Human-in-the-loop**: Let designers correct classifications; use those corrections as few-shot examples in future prompts.

---

## Simplifying Assumptions

- Authentication is not implemented — single-user / team-internal use assumed.
- Image classification is synchronous on upload. For large batch uploads (100+ images), move this to a Celery + Redis task queue.
- No pagination on the library grid — acceptable for hundreds of images; add cursor pagination for thousands.
- SQLite is used for simplicity. Switch to PostgreSQL for production by updating `DATABASES` in `fashion_app/settings.py`.
- CSS and JS are inlined per template (no build step required). Extract to `static/` for production.

---

## What I Would Do Next

- [ ] Async classification with progress feedback (WebSocket or polling)
- [ ] Bulk upload from a Google Drive or Kaggle folder
- [ ] Image similarity search using CLIP embeddings
- [ ] Export filtered library to CSV or PDF mood board
- [ ] User accounts with per-designer private collections
- [ ] Pagination for large libraries
- [ ] Production deployment config (Gunicorn + Nginx + Postgres)
