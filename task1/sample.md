  ROLE
You are a senior full-stack engineer and UI/UX designer. Build a production-grade, deployable web application called "CIFAR-10 Vision" using Flask. Work in Planning mode first: show me the plan and file tree, then implement, run the app, test it in the browser, and fix any issues before you finish.

GOAL
A user uploads an image and the app predicts which of the 10 CIFAR-10 classes it belongs to, using my already-trained Keras model file "cifar10_ann_model.h5". The app shows the predicted class, the confidence, and the probability for all 10 classes. A "Clear" option resets everything, including previous results.

MODEL FACTS (follow exactly, do not retrain or change the model)
- File: cifar10_ann_model.h5, loaded once at startup with tensorflow.keras.models.load_model.
- It is a Sequential ANN: Flatten on input shape (32, 32, 3), three Dense+BatchNorm+Dropout blocks (1024, 512, 256), then Dense(10, softmax).
- Preprocessing must match training: open with Pillow, convert to RGB, resize to 32x32, convert to a float32 numpy array, divide by 255.0, then add a batch dimension so the shape is (1, 32, 32, 3).
- Class order: airplane, automobile, bird, cat, deer, dog, frog, horse, ship, truck.
- Prediction: argmax for the class, max probability times 100 for confidence.
- Keep the 10-class probability vector for the UI.

FEATURES
1. Upload: drag-and-drop zone plus a click-to-browse button. Accept png, jpg, jpeg, webp. Maximum 5 MB. Show an instant client-side preview before predicting.
2. Predict button: sends the image to the backend with fetch (no page reload). Show a loading state with a spinner or skeleton while waiting.
3. Result card: predicted class name with an icon or emoji, confidence percentage in an animated circular gauge, and a horizontal bar chart of all 10 class probabilities with the top class highlighted. Draw the bars with plain HTML/CSS/JS or a lightweight library, no heavy frameworks.
4. Low-confidence notice: if confidence is below 50%, show a gentle message that the model is unsure. Also add a small, honest note that this model is a simple ANN trained on 32x32 images, so real-world photos may be misclassified.
5. Clear button: resets the preview, the file input, the result card, the chart, and any error messages, and returns the UI to its empty state with a smooth animation. Also include a "Clear history" button.
6. Prediction history: keep the last 5 predictions in the browser (thumbnail, label, confidence), stored in localStorage, shown in a side panel or strip. Clearing history wipes it.
7. Friendly error handling: wrong file type, file too large, no file selected, corrupt image, model failure. Show toast notifications, never raw stack traces.
8. Do not save uploaded images permanently. Process them in memory and discard them.

API
- GET / renders the page.
- POST /api/predict takes multipart form field "image" and returns JSON with: success, predicted_class, confidence, probabilities (a dict of class to percentage), and inference_ms. On failure return JSON with success false, an error message, and the right HTTP status (400, 413, 415, or 500).
- GET /health returns {"status": "ok", "model_loaded": true}.

UI/UX DESIGN
- Premium dark theme. Deep midnight navy background (around #0B1020) with a subtle animated gradient mesh. Accent gradient from electric violet (#7C3AED) to cyan (#22D3EE), with a soft gold (#F5C26B) used sparingly for highlights.
- Glassmorphism cards: translucent surfaces, backdrop blur, 1px soft borders, generous rounded corners (20 to 24px), layered shadows.
- Typography: Inter for body and Poppins or Sora for headings, loaded from Google Fonts. Clear hierarchy, comfortable spacing.
- Hero section with the title, a one-line description, and small badges: "10 classes", "Keras ANN", "Flask".
- A drop zone with a dashed glowing border that reacts on hover and drag-over.
- Micro-interactions: button hover lifts, gauge animates from 0 to the value, bars grow in with easing, result card fades and slides up.
- Fully responsive (mobile first), keyboard accessible, visible focus states, proper aria labels, and good color contrast. Respect prefers-reduced-motion.
- Include a small "Supported classes" row of 10 chips at the bottom.
- Optional: a dark/light theme toggle remembered in localStorage.

FOLDER STRUCTURE (production grade)
cifar10-vision/
  app/
    __init__.py          (application factory create_app)
    config.py            (Dev, Prod, Test config classes, read from env)
    routes/
      __init__.py
      main.py            (page route, health)
      api.py             (prediction endpoint, blueprint)
    services/
      __init__.py
      model_service.py   (loads model once, singleton, predict method)
      image_service.py   (validation and preprocessing)
    utils/
      __init__.py
      logger.py
      constants.py       (class names, allowed extensions, limits)
    ml_models/
      cifar10_ann_model.h5
    templates/
      base.html
      index.html
    static/
      css/  (main.css, split into variables, layout, components)
      js/   (app.js, ui.js, api.js, history.js)
      img/  (favicon, logo svg)
  tests/
    test_api.py
    test_preprocessing.py
  wsgi.py                (entry point for gunicorn)
  run.py                 (local dev entry)
  requirements.txt       (pinned versions)
  Dockerfile
  .dockerignore
  .gitignore
  .env.example
  Procfile
  README.md

ENGINEERING REQUIREMENTS
- Application factory pattern with blueprints. No business logic inside route functions; routes call services.
- Load the model once at startup, not per request. Handle a missing model file with a clear startup error.
- Set MAX_CONTENT_LENGTH to 5 MB. Validate the extension and verify the file really is an image with Pillow before predicting.
- Use environment variables for config (SECRET_KEY, FLASK_ENV, MODEL_PATH). Provide .env.example.
- Use Python logging with a sensible format. Log each prediction's time and class, but never log user images.
- Add basic security: secure headers, no debug mode in production, no file written to disk.
- Type hints and docstrings on all Python functions. Clean, commented, PEP 8 code.
- Write pytest tests: health route, successful prediction with a generated test image, rejection of non-images, rejection of oversized files.
- Pin a TensorFlow and Keras version compatible with loading an .h5 file, and mention it in the README.

DEPLOYMENT
- Dockerfile using a slim Python image, installing requirements, running gunicorn with 1 or 2 workers and a longer timeout for the first model load.
- Procfile for Render or Heroku style hosting.
- README with: project overview, screenshots placeholder, local setup steps, how to run tests, how to run with Docker, and deployment steps for Render and for a generic VPS.

ACCEPTANCE CHECKLIST (verify before finishing)
- App starts with python run.py and opens in the browser with no console errors.
- Uploading a valid image shows a preview, then a prediction with confidence and all 10 probabilities.
- The Clear button fully resets the UI. Clear history empties the stored list.
- Invalid and oversized files show friendly toasts.
- The layout works at mobile, tablet, and desktop widths.
- All pytest tests pass.
- Take a screenshot of the final UI and walk me through how to run it.