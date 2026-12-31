/**
 * UI rendering helpers, animations, theme toggle, and toast notifications.
 */

const GAUGE_CIRCUMFERENCE = 2 * Math.PI * 50; // r = 50 -> ~314.16
const THEME_STORAGE_KEY = "cifar10_vision_theme";

const prefersReducedMotion = () =>
  window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/**
 * Query and cache all DOM elements once.
 */
export function getElements() {
  return {
    root: document.getElementById("app-root"),
    themeToggle: document.getElementById("theme-toggle"),
    imageInput: document.getElementById("image-input"),
    dropZone: document.getElementById("drop-zone"),
    dropPlaceholder: document.getElementById("drop-placeholder"),
    browseBtn: document.getElementById("browse-btn"),
    replaceBtn: document.getElementById("replace-btn"),
    previewWrapper: document.getElementById("preview-wrapper"),
    previewImage: document.getElementById("preview-image"),
    previewFilename: document.getElementById("preview-filename"),
    previewDetails: document.getElementById("preview-details"),
    inlineError: document.getElementById("inline-error"),
    predictBtn: document.getElementById("predict-btn"),
    predictBtnLabel: document.querySelector("#predict-btn .btn-label"),
    clearBtn: document.getElementById("clear-btn"),
    latencyChip: document.getElementById("latency-chip"),
    resultEmpty: document.getElementById("result-empty"),
    resultLoading: document.getElementById("result-loading"),
    resultContent: document.getElementById("result-content"),
    resultIcon: document.getElementById("result-icon"),
    resultClass: document.getElementById("result-class"),
    confidenceTag: document.getElementById("result-confidence-tag"),
    gaugeContainer: document.getElementById("gauge-container"),
    gaugeProgress: document.getElementById("gauge-progress"),
    gaugeValue: document.getElementById("gauge-value"),
    lowConfBanner: document.getElementById("low-confidence-banner"),
    probabilityList: document.getElementById("probability-list"),
    historyEmpty: document.getElementById("history-empty"),
    historyList: document.getElementById("history-list"),
    clearHistoryBtn: document.getElementById("clear-history-btn"),
    classChips: Array.from(document.querySelectorAll(".class-chip")),
    toastContainer: document.getElementById("toast-container"),
  };
}

/**
 * Show a dismissible toast notification.
 *
 * @param {HTMLElement} container
 * @param {string} message
 * @param {"error"|"success"|"info"} [type="info"]
 */
export function showToast(container, message, type = "info") {
  const toast = document.createElement("div");
  toast.className = `toast toast--${type}`;
  toast.setAttribute("role", type === "error" ? "alert" : "status");

  const dot = document.createElement("span");
  dot.className = "toast-dot";
  dot.setAttribute("aria-hidden", "true");

  const text = document.createElement("span");
  text.className = "toast-message";
  text.textContent = message;

  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "toast-close";
  closeBtn.setAttribute("aria-label", "Dismiss notification");
  closeBtn.textContent = "×";

  const dismiss = () => {
    toast.classList.add("is-leaving");
    setTimeout(() => toast.remove(), 220);
  };

  closeBtn.addEventListener("click", dismiss);
  toast.append(dot, text, closeBtn);
  container.appendChild(toast);

  // Keep toast stack tidy.
  while (container.children.length > 4) {
    container.firstElementChild.remove();
  }

  setTimeout(dismiss, 4500);
}

/**
 * Format byte sizes nicely for the preview metadata row.
 *
 * @param {number} bytes
 * @returns {string}
 */
export function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

/**
 * Display or hide the inline upload validation error.
 */
export function setInlineError(el, message = "") {
  if (!message) {
    el.textContent = "";
    el.classList.add("is-hidden");
    return;
  }
  el.textContent = message;
  el.classList.remove("is-hidden");
}

/**
 * Show the instant client-side image preview.
 */
export function showPreview(els, dataUrl, file) {
  els.previewImage.src = dataUrl;
  els.previewFilename.textContent = file.name;
  els.previewDetails.textContent = formatBytes(file.size);

  els.dropPlaceholder.classList.add("is-hidden");
  els.previewWrapper.classList.remove("is-hidden");
  els.dropZone.classList.add("has-preview");

  els.predictBtn.disabled = false;
  els.clearBtn.disabled = false;
  setInlineError(els.inlineError, "");
}

/**
 * Switch the result panel between "empty", "loading", and "result".
 */
export function setResultState(els, state) {
  els.resultEmpty.classList.toggle("is-hidden", state !== "empty");
  els.resultLoading.classList.toggle("is-hidden", state !== "loading");
  els.resultContent.classList.toggle("is-hidden", state !== "result");
}

/**
 * Update Predict button loading indicator.
 */
export function setLoadingButton(els, loading) {
  els.predictBtn.classList.toggle("is-loading", loading);
  els.predictBtn.disabled = loading;
  els.clearBtn.disabled = loading;
  els.predictBtnLabel.textContent = loading ? "Predicting…" : "Predict";
}

/**
 * Animate the circular SVG confidence gauge from 0 to target percentage.
 */
function animateGauge(els, targetPct, isLow) {
  const clamped = Math.max(0, Math.min(100, targetPct));
  const offset = GAUGE_CIRCUMFERENCE * (1 - clamped / 100);

  els.gaugeProgress.classList.toggle("is-low", isLow);
  els.gaugeContainer.setAttribute("aria-label", `Confidence: ${clamped.toFixed(1)} percent`);

  if (prefersReducedMotion()) {
    els.gaugeProgress.style.strokeDashoffset = String(offset);
    els.gaugeValue.textContent = `${clamped.toFixed(1)}%`;
    return;
  }

  // Reset to 0 first so every new prediction animates smoothly.
  els.gaugeProgress.style.transition = "none";
  els.gaugeProgress.style.strokeDashoffset = String(GAUGE_CIRCUMFERENCE);
  els.gaugeProgress.getBoundingClientRect(); // force reflow
  els.gaugeProgress.style.transition = "";
  els.gaugeProgress.style.strokeDashoffset = String(offset);

  const duration = 750;
  const start = performance.now();

  const tick = (now) => {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    els.gaugeValue.textContent = `${(clamped * eased).toFixed(1)}%`;
    if (t < 1) {
      requestAnimationFrame(tick);
    } else {
      els.gaugeValue.textContent = `${clamped.toFixed(1)}%`;
    }
  };

  requestAnimationFrame(tick);
}

/**
 * Highlight the matching chip inside the Supported Classes row.
 */
export function highlightClassChip(els, activeClassId = "") {
  els.classChips.forEach((chip) => {
    chip.classList.toggle("is-active", Boolean(activeClassId) && chip.dataset.class === activeClassId);
  });
}

/**
 * Render the prediction result card and animate the 10-class probability bars.
 */
export function renderResult(els, result, classMetaMap, lowConfidenceThreshold) {
  const topMeta = classMetaMap.get(result.predicted_class) || {
    label: result.predicted_class,
    icon: "✨",
  };
  const confidence = Number(result.confidence) || 0;
  const isLow = confidence < lowConfidenceThreshold;

  els.resultIcon.textContent = topMeta.icon;
  els.resultClass.textContent = topMeta.label;

  els.confidenceTag.classList.toggle("is-low", isLow);
  if (isLow) {
    els.confidenceTag.textContent = "Low confidence";
  } else if (confidence >= 75) {
    els.confidenceTag.textContent = "High confidence";
  } else {
    els.confidenceTag.textContent = "Moderate confidence";
  }

  els.lowConfBanner.classList.toggle("is-hidden", !isLow);

  els.latencyChip.textContent = `${Number(result.inference_ms).toFixed(0)} ms`;
  els.latencyChip.classList.remove("is-hidden");

  // Sort classes highest probability -> lowest.
  const entries = Object.entries(result.probabilities || {}).sort((a, b) => b[1] - a[1]);
  els.probabilityList.textContent = "";

  const fills = [];
  entries.forEach(([classId, pct]) => {
    const meta = classMetaMap.get(classId) || { label: classId, icon: "•" };
    const value = Math.max(0, Math.min(100, Number(pct) || 0));
    const isTop = classId === result.predicted_class;

    const li = document.createElement("li");
    li.className = isTop ? "prob-row is-top" : "prob-row";

    const label = document.createElement("span");
    label.className = "prob-label";
    label.textContent = `${meta.icon} ${meta.label}`;

    const track = document.createElement("div");
    track.className = "prob-track";
    track.setAttribute("role", "progressbar");
    track.setAttribute("aria-label", `${meta.label} probability`);
    track.setAttribute("aria-valuenow", value.toFixed(1));
    track.setAttribute("aria-valuemin", "0");
    track.setAttribute("aria-valuemax", "100");

    const fill = document.createElement("div");
    fill.className = "prob-fill";
    track.appendChild(fill);

    const val = document.createElement("span");
    val.className = "prob-value";
    val.textContent = `${value.toFixed(1)}%`;

    li.append(label, track, val);
    els.probabilityList.appendChild(li);
    fills.push({ fill, width: `${value}%` });
  });

  setResultState(els, "result");
  highlightClassChip(els, result.predicted_class);
  animateGauge(els, confidence, isLow);

  // Grow bars in with easing on next animation frame.
  if (prefersReducedMotion()) {
    fills.forEach(({ fill, width }) => {
      fill.style.width = width;
    });
  } else {
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        fills.forEach(({ fill, width }) => {
          fill.style.width = width;
        });
      });
    });
  }
}

/**
 * Render the last-5 prediction history strip.
 */
export function renderHistory(els, items) {
  els.historyList.textContent = "";

  const hasItems = items.length > 0;
  els.historyEmpty.classList.toggle("is-hidden", hasItems);
  els.historyList.classList.toggle("is-hidden", !hasItems);
  els.clearHistoryBtn.disabled = !hasItems;

  if (!hasItems) return;

  items.forEach((item) => {
    const li = document.createElement("li");
    li.className = "history-item";

    const img = document.createElement("img");
    img.className = "history-thumb";
    img.src = item.thumbnail || "";
    img.alt = `${item.label} thumbnail`;

    const meta = document.createElement("div");
    meta.className = "history-meta";

    const label = document.createElement("span");
    label.className = "history-label";
    label.textContent = `${item.icon || ""} ${item.label}`.trim();

    const conf = document.createElement("span");
    conf.className = "history-conf";
    conf.textContent = `${Number(item.confidence).toFixed(1)}% confidence`;

    const time = document.createElement("span");
    time.className = "history-time";
    time.textContent = item.timestamp || "";

    meta.append(label, conf, time);
    li.append(img, meta);
    els.historyList.appendChild(li);
  });
}

/**
 * Reset the entire upload and result UI back to the empty state.
 */
export function resetWorkspace(els) {
  els.imageInput.value = "";
  els.previewImage.removeAttribute("src");
  els.previewFilename.textContent = "—";
  els.previewDetails.textContent = "";

  els.previewWrapper.classList.add("is-hidden");
  els.dropPlaceholder.classList.remove("is-hidden");
  els.dropZone.classList.remove("has-preview", "is-dragover");

  els.predictBtn.disabled = true;
  els.predictBtn.classList.remove("is-loading");
  els.predictBtnLabel.textContent = "Predict";
  els.clearBtn.disabled = true;

  els.latencyChip.classList.add("is-hidden");
  els.latencyChip.textContent = "— ms";
  els.probabilityList.textContent = "";
  els.gaugeProgress.style.strokeDashoffset = String(GAUGE_CIRCUMFERENCE);
  els.gaugeValue.textContent = "0%";
  els.lowConfBanner.classList.add("is-hidden");

  setInlineError(els.inlineError, "");
  highlightClassChip(els, "");
  setResultState(els, "empty");
}

/**
 * Wire up the dark/light theme toggle persisted in localStorage.
 */
export function initThemeToggle(toggleBtn) {
  toggleBtn.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || "dark";
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try {
      localStorage.setItem(THEME_STORAGE_KEY, next);
    } catch (_err) {
      // Ignore storage errors.
    }
  });
}
