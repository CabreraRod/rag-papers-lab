// The models already downloaded to this device.
const CACHE = "models-1"; // raise the number when site/models changes

export const modelUrl = (name) => new URL(`models/${name}`, import.meta.url).href;

/** The store, without the models of older versions. Null where the browser offers none. */
export async function openSaved() {
  if (!("caches" in globalThis)) return null;
  try {
    for (const name of await caches.keys()) if (name.startsWith("models-") && name !== CACHE) await caches.delete(name);
    return await caches.open(CACHE);
  } catch {
    return null; // private windows may refuse
  }
}

export async function isSaved(...names) {
  const saved = await openSaved();
  if (!saved) return false;
  const found = await Promise.all(names.map((name) => saved.match(modelUrl(name))));
  return found.every(Boolean);
}
