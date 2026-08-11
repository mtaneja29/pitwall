// One place for every backend call. Two layers:
//   1. Static precomputed JSON on the CDN (frontend/public/data/) — instant,
//      no backend. Covers the races we've pre-generated (see the manifest).
//   2. The live API — dynamic fallback for anything not precomputed.
// VITE_API_URL (in .env.local) points the fallback at a local/other backend.
const API = import.meta.env.VITE_API_URL || "https://pitwall-9t5c.onrender.com";

// Static files live under the site's base path (Vite serves public/ at root).
const STATIC_BASE = `${import.meta.env.BASE_URL}data`;

// Load the precompute manifest once. It lists which keys exist as static
// files. Missing or unreadable -> empty sets, so everything falls back to
// the live API and the app still works with no precomputed data at all.
const manifestPromise = fetch(`${STATIC_BASE}/manifest.json`)
  .then((r) => (r.ok ? r.json() : null))
  .then((m) => ({
    schedule: new Set(m?.schedule ?? []),
    drivers: new Set(m?.drivers ?? []),
    telemetry: new Set(m?.telemetry ?? []),
  }))
  .catch(() => ({ schedule: new Set(), drivers: new Set(), telemetry: new Set() }));

async function getJSON(path) {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) {
    // FastAPI puts the human-readable reason in {detail: "..."} — surface
    // that ("No lap found for VER") instead of a bare status code.
    let detail;
    try {
      detail = (await res.json()).detail;
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail || `Server returned ${res.status}`);
  }
  return res.json();
}

// Static-first: if `key` is in the manifest, fetch the CDN file; otherwise
// (or if that file 404s) fall through to the live API path.
async function routed(category, key, staticPath, livePath) {
  const manifest = await manifestPromise;
  if (manifest[category].has(key)) {
    const res = await fetch(`${STATIC_BASE}/${staticPath}`);
    if (res.ok) return res.json();
  }
  return getJSON(livePath);
}

export const ping = () => getJSON("/");

export const fetchSchedule = (year) =>
  routed("schedule", String(year), `schedule/${year}.json`, `/schedule?year=${year}`);

export const fetchDrivers = (year, round, session) =>
  routed(
    "drivers",
    `${year}-${round}-${session}`,
    `drivers/${year}-${round}-${session}.json`,
    `/drivers?year=${year}&round=${round}&session=${session}`
  );

export async function fetchTelemetry(year, round, driver, session) {
  const key = `${year}-${round}-${session}-${driver}`;
  const manifest = await manifestPromise;
  if (manifest.telemetry.has(key)) {
    const res = await fetch(`${STATIC_BASE}/telemetry/${key}.json`);
    if (res.ok) return res.json(); // CDN hit — instant, no backend
  }
  // Not precomputed: hit the live API, with one retry for cold-start drops.
  const path = `/telemetry?year=${year}&round=${round}&driver=${driver}&session=${session}`;
  try {
    return await getJSON(path);
  } catch (err) {
    if (err.message !== "Failed to fetch") throw err;
    await new Promise((resolve) => setTimeout(resolve, 8000));
    return getJSON(path);
  }
}
