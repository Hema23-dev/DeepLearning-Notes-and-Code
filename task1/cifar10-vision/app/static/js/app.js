/**
 * Main client-side entry point wiring upload, prediction, reset, and history.
 */

import { predictImage } from "./api.js";
import { addHistoryEntry, clearHistory, createThumbnail, loadHistory } from "./history.js";
import {
  getElements,
  initThemeToggle,
  renderHistory,
  renderResult,
  resetWorkspace,
  setInlineError,
  setLoadingButton,
  setResultState,
  showPreview,
  showToast,
} from "./ui.js";

const ALLOWED_EXTENSIONS = new Set(["png", "jpg", "jpeg", "webp"]);
const ALLOWED_MIME_TYPES = new Set(["image/png", "image/jpeg", "image/webp"]);

function parseClassMeta() {
  const el = document.getElementById("class-meta-data");
  const map = new Map();
  if (!el) return map;
  try {
    const items = JSON.parse(el.textContent || "[]");
    items.forEach((item) => map.set(item.id, item));
  } catch (_err) {
    // Fallback gracefully to raw class ids.
  }
  return map;
}

function getExtension(filename) {
  const dot = filename.lastIndexOf(".");
  return dot === -1 ? "" : filename.slice(dot + 1).toLowerCase();
}

function bootstrap() {
  const els = getElements();
  if (!els.root) return;

  const maxMb = Number(els.root.dataset.maxMb) || 5;
  const maxBytes = maxMb * 1024 * 1024;
  const lowConfThreshold = Number(els.root.dataset.lowConf) || 50;
  const classMetaMap = parseClassMeta();

  let selectedFile = null;
  let previewDataUrl = "";
  let isPredicting = false;

  initThemeToggle(els.themeToggle);
  renderHistory(els, loadHistory());

  function reportError(message) {
    setInlineError(els.inlineError, message);
    showToast(els.toastContainer, message, "error");
  }

  function validateFile(file) {
    if (!file) {
      return "Please select an image file first.";
    }
    const ext = getExtension(file.name);
    if (!ALLOWED_EXTENSIONS.has(ext) || (file.type && !ALLOWED_MIME_TYPES.has(file.type))) {
      return "Unsupported file type. Please upload a PNG, JPG, JPEG, or WebP image.";
    }
    if (file.size === 0) {
      return "The selected file is empty. Please choose another image.";
    }
    if (file.size > maxBytes) {
      return `File is too large (${(file.size / (1024 * 1024)).toFixed(2)} MB). Maximum allowed size is ${maxMb} MB.`;
    }
    return "";
  }

  function handleFile(file) {
    if (isPredicting) return;
    const error = validateFile(file);
    if (error) {
      els.imageInput.value = "";
      reportError(error);
      return;
    }

    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result !== "string") {
        reportError("Could not read the selected image. Please try another file.");
        return;
      }
      selectedFile = file;
      previewDataUrl = reader.result;
      showPreview(els, previewDataUrl, file);
      setResultState(els, "empty");
      els.latencyChip.classList.add("is-hidden");
    };
    reader.onerror = () => {
      reportError("Could not preview this file. It may be corrupt or unreadable.");
    };
    reader.readAsDataURL(file);
  }

  // Open file picker.
  function openPicker() {
    if (isPredicting) return;
    els.imageInput.click();
  }

  els.browseBtn.addEventListener("click", (event) => {
    event.stopPropagation();
    openPicker();
  });

  els.replaceBtn.addEventListener("click", (event) => {
    event.stopPropagation();
    openPicker();
  });

  els.dropZone.addEventListener("click", () => {
    if (!els.dropZone.classList.contains("has-preview")) {
      openPicker();
    }
  });

  els.dropZone.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openPicker();
    }
  });

  els.imageInput.addEventListener("change", () => {
    const file = els.imageInput.files && els.imageInput.files[0];
    if (file) handleFile(file);
  });

  // Drag-and-drop interactions.
  ["dragenter", "dragover"].forEach((evtName) => {
    els.dropZone.addEventListener(evtName, (event) => {
      event.preventDefault();
      event.stopPropagation();
      if (!isPredicting) {
        els.dropZone.classList.add("is-dragover");
      }
    });
  });

  ["dragleave", "dragend"].forEach((evtName) => {
    els.dropZone.addEventListener(evtName, (event) => {
      event.preventDefault();
      event.stopPropagation();
      if (!els.dropZone.contains(event.relatedTarget)) {
        els.dropZone.classList.remove("is-dragover");
      }
    });
  });

  els.dropZone.addEventListener("drop", (event) => {
    event.preventDefault();
    event.stopPropagation();
    els.dropZone.classList.remove("is-dragover");
    const files = event.dataTransfer && event.dataTransfer.files;
    if (files && files.length > 0) {
      handleFile(files[0]);
    }
  });

  // Prevent browser from opening dropped files outside the drop zone.
  window.addEventListener("dragover", (event) => event.preventDefault());
  window.addEventListener("drop", (event) => event.preventDefault());

  // Predict action.
  els.predictBtn.addEventListener("click", async () => {
    if (!selectedFile) {
      reportError("Please upload an image before clicking Predict.");
      return;
    }

    isPredicting = true;
    setInlineError(els.inlineError, "");
    setLoadingButton(els, true);
    setResultState(els, "loading");

    try {
      const result = await predictImage(selectedFile);
      renderResult(els, result, classMetaMap, lowConfThreshold);

      const meta = classMetaMap.get(result.predicted_class) || {
        label: result.predicted_class,
        icon: "✨",
      };
      const thumbnail = await createThumbnail(previewDataUrl, 72);
      const updated = addHistoryEntry({
        thumbnail,
        label: meta.label,
        icon: meta.icon,
        confidence: result.confidence,
      });
      renderHistory(els, updated);
    } catch (err) {
      setResultState(els, "empty");
      reportError(err.message || "Prediction failed. Please try again.");
    } finally {
      isPredicting = false;
      setLoadingButton(els, false);
    }
  });

  // Clear workspace action.
  els.clearBtn.addEventListener("click", () => {
    if (isPredicting) return;
    selectedFile = null;
    previewDataUrl = "";
    resetWorkspace(els);
  });

  // Clear history action.
  els.clearHistoryBtn.addEventListener("click", () => {
    clearHistory();
    renderHistory(els, []);
    showToast(els.toastContainer, "Prediction history cleared.", "success");
  });
}

bootstrap();
