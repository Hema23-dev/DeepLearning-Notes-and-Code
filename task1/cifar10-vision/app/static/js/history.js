/**
 * Local prediction history manager (stores last 5 entries in localStorage).
 */

const STORAGE_KEY = "cifar10_vision_history";
const MAX_HISTORY = 5;

/**
 * Safely read history entries from localStorage.
 *
 * @returns {Array<{id: string, thumbnail: string, label: string, icon: string, confidence: number, timestamp: string}>}
 */
export function loadHistory() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.slice(0, MAX_HISTORY) : [];
  } catch (_err) {
    return [];
  }
}

/**
 * Persist history entries to localStorage.
 *
 * @param {Array} items
 */
function saveHistory(items) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items.slice(0, MAX_HISTORY)));
  } catch (_err) {
    // Gracefully skip if quota is exceeded or storage is blocked.
  }
}

/**
 * Add a prediction entry to the front of history and return the updated list.
 *
 * @param {{thumbnail: string, label: string, icon: string, confidence: number}} entry
 * @returns {Array}
 */
export function addHistoryEntry(entry) {
  const existing = loadHistory();
  const nextItem = {
    id: `${Date.now()}-${Math.random().toString(16).slice(2, 7)}`,
    thumbnail: entry.thumbnail,
    label: entry.label,
    icon: entry.icon,
    confidence: Number(entry.confidence),
    timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
  };

  const updated = [nextItem, ...existing].slice(0, MAX_HISTORY);
  saveHistory(updated);
  return updated;
}

/**
 * Clear all stored prediction history.
 */
export function clearHistory() {
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch (_err) {
    // Ignore storage errors.
  }
}

/**
 * Create a lightweight square data-URL thumbnail so localStorage stays small.
 *
 * @param {string} dataUrl - Full image preview data URL.
 * @param {number} [size=72] - Output width/height in pixels.
 * @returns {Promise<string>}
 */
export function createThumbnail(dataUrl, size = 72) {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => {
      try {
        const canvas = document.createElement("canvas");
        canvas.width = size;
        canvas.height = size;
        const ctx = canvas.getContext("2d");
        if (!ctx) {
          resolve(dataUrl);
          return;
        }
        // Center-crop square thumbnail.
        const minSide = Math.min(img.width, img.height);
        const sx = (img.width - minSide) / 2;
        const sy = (img.height - minSide) / 2;
        ctx.drawImage(img, sx, sy, minSide, minSide, 0, 0, size, size);
        resolve(canvas.toDataURL("image/jpeg", 0.72));
      } catch (_err) {
        resolve("");
      }
    };
    img.onerror = () => resolve("");
    img.src = dataUrl;
  });
}
