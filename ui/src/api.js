async function request(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    const body = await response.text();
    let message = body;
    try {
      const parsed = JSON.parse(body);
      message = typeof parsed.detail === "string" ? parsed.detail : JSON.stringify(parsed.detail ?? parsed);
    } catch {
      // Non-JSON errors are shown as returned by the server.
    }
    throw new Error(message || `Request failed (${response.status})`);
  }
  return response.json();
}

export const getReady = (signal) => request("/api/ready", { signal });
export const getCatalog = (signal) => request("/api/boots", { signal });
export const getGallery = (id, signal) =>
  request(`/api/boots/${encodeURIComponent(id)}/gallery`, { signal });
export const search = (payload) =>
  request("/api/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

export function readImage(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error("Could not read the selected photo."));
    reader.readAsDataURL(blob);
  });
}

export async function encodeGalleryImage(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Could not load catalog photo (${response.status}).`);
  const data = await readImage(await response.blob());
  return data.split(",", 2)[1];
}
