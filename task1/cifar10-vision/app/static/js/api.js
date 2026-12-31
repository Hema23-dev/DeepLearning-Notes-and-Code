/**
 * Backend API client for CIFAR-10 Vision.
 */

/**
 * Send an uploaded image file to POST /api/predict.
 *
 * @param {File} file - Selected image file.
 * @returns {Promise<{success: boolean, predicted_class: string, confidence: number, probabilities: Record<string, number>, inference_ms: number}>}
 */
export async function predictImage(file) {
  const formData = new FormData();
  formData.append("image", file);

  let response;
  try {
    response = await fetch("/api/predict", {
      method: "POST",
      body: formData,
      headers: {
        Accept: "application/json",
      },
    });
  } catch (_networkErr) {
    throw new Error("Could not reach the server. Check that the app is running and try again.");
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch (_jsonErr) {
    payload = null;
  }

  if (!response.ok || !payload || payload.success !== true) {
    const serverMessage = payload && typeof payload.error === "string" ? payload.error : null;
    throw new Error(serverMessage || `Prediction failed (HTTP ${response.status}).`);
  }

  return payload;
}
