# CIFAR-10 Vision

A production-grade, deployable **Flask** web application that classifies uploaded images into the 10 **CIFAR-10** categories using your trained Keras Artificial Neural Network (`cifar10_ann_model.h5`).

## Screenshots

> _Placeholder: add desktop and mobile screenshots of the dark and light themes here after placing `cifar10_ann_model.h5`._

## Features

- **Drag-and-drop & browse upload** (`PNG`, `JPG`, `JPEG`, `WebP`, max `5 MB`) with instant client-side preview.
- **In-memory inference only** — uploaded files are validated with Pillow, resized to `32×32` RGB, normalized to `[0, 1]`, classified, and immediately discarded (never saved to disk).
- **Animated results** — SVG circular confidence gauge (`0% → score`), sorted 10-class horizontal probability bar chart, inference latency chip, and active chip highlight.
- **Honest confidence feedback** — gentle low-confidence banner below `50%` plus a note about the `32×32` ANN benchmark (`54.24%` test accuracy in `Task1_ANN_Colored_Image.ipynb`).
- **Clear & history** — full `Clear` reset button plus `localStorage`-backed history of the last 5 predictions with a `Clear history` control.
- **Dark & light themes** — midnight navy `#0B1020` glassmorphism dark theme by default with an accessible theme toggle remembered in `localStorage`.
- **Hardened API** — application factory pattern, blueprints, singleton model loader, security headers (including CSP), structured logging (no image data logged), and JSON error handling (`400`, `413`, `415`, `500`).

## Model & Version Compatibility

This app matches `Task1_ANN_Colored_Image.ipynb` exactly:

- **Architecture:** `Sequential` — `Flatten((32, 32, 3))` → `Dense(1024, relu) + BatchNorm + Dropout(0.3)` → `Dense(512, relu) + BatchNorm + Dropout(0.3)` → `Dense(256, relu) + BatchNorm + Dropout(0.2)` → `Dense(10, softmax)` (`3,812,618` parameters).
- **Class order:** `airplane`, `automobile`, `bird`, `cat`, `deer`, `dog`, `frog`, `horse`, `ship`, `truck`.
- **Preprocessing:** Pillow open → EXIF transpose → RGB convert → resize `32×32` → `float32 / 255.0` → batch shape `(1, 32, 32, 3)`.
- **Pinned ML versions:** `tensorflow==2.22.1` and `keras==3.12.4` (matching the notebook environment that saved `cifar10_ann_model.h5`).

> **Important:** Copy your trained `cifar10_ann_model.h5` file into:
> ```text
> cifar10-vision/app/ml_models/cifar10_ann_model.h5
> ```
> (or point `MODEL_PATH` to its location).

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Renders the web application. |
| `GET` | `/health` | Returns `{"status": "ok", "model_loaded": true|false}`. |
| `POST` | `/api/predict` | Accepts multipart form field `image` and returns `success`, `predicted_class`, `confidence`, `probabilities`, and `inference_ms`. |

## Local Setup

```bash
cd cifar10-vision

# 1. (Optional) Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install pinned dependencies
pip install -r requirements.txt

# 3. Copy environment template and adjust if needed
cp .env.example .env

# 4. Place your trained model file
cp /path/to/cifar10_ann_model.h5 app/ml_models/cifar10_ann_model.h5

# 5. Start the development server
python run.py
```

Open **http://127.0.0.1:5000** in your browser.

## Running Tests

```bash
pytest -v
```

Tests cover `/health`, image preprocessing (`RGB` conversion, `32×32` resize, `float32` scaling, `(1, 32, 32, 3)` shape), valid predictions, missing files, invalid extensions (`415`), corrupt images (`400`), and oversized uploads (`413`).

## Running with Docker

Ensure `app/ml_models/cifar10_ann_model.h5` is present (or mount it as a read-only volume):

```bash
docker build -t cifar10-vision .
docker run -p 8000:8000 \
  -e SECRET_KEY="change-me-to-a-random-hex-string" \
  cifar10-vision
```

Or mount the model file without baking it into the image:

```bash
docker run -p 8000:8000 \
  -e SECRET_KEY="change-me-to-a-random-hex-string" \
  -v /absolute/path/to/cifar10_ann_model.h5:/app/app/ml_models/cifar10_ann_model.h5:ro \
  cifar10-vision
```

## Deployment

### Render

1. Push `cifar10-vision/` (including `app/ml_models/cifar10_ann_model.h5`, or attach a persistent disk) to GitHub.
2. Create a **New Web Service** on Render pointing to the repo.
3. Choose **Python** (uses `Procfile`) or **Docker** (uses `Dockerfile`).
4. Set environment variables:
   - `FLASK_ENV=production`
   - `SECRET_KEY=<generated random secret>`
   - `REQUIRE_MODEL_ON_STARTUP=true`
   - `MODEL_PATH=app/ml_models/cifar10_ann_model.h5`
5. Set the Health Check Path to `/health`.

### Generic Linux VPS (Ubuntu + Gunicorn + Nginx)

1. Clone the repo and install dependencies inside a `.venv`.
2. Copy `cifar10_ann_model.h5` into `app/ml_models/` and configure `.env` with `FLASK_ENV=production` and a strong `SECRET_KEY`.
3. Run Gunicorn behind a systemd service:
   ```bash
   gunicorn --bind 127.0.0.1:8000 --workers 1 --threads 4 --timeout 120 wsgi:app
   ```
4. Proxy port `80`/`443` via Nginx to `http://127.0.0.1:8000` with `client_max_body_size 6M;` and TLS (e.g., Certbot).
