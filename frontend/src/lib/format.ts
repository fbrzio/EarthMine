import type { BBox } from '../api/types';

const DASH = '\u2014';

export function isNum(v: unknown): v is number {
  return typeof v === 'number' && Number.isFinite(v);
}

/** Fixed decimals, or a dash when the value is missing. */
export function fmt(v: number | null | undefined, digits = 2): string {
  return isNum(v) ? v.toFixed(digits) : DASH;
}

export function fmtInt(v: number | null | undefined): string {
  return isNum(v) ? Math.round(v).toLocaleString('en-AU') : DASH;
}

/** A 0-1 share as a whole percentage. */
export function fmtShare(v: number | null | undefined): string {
  return isNum(v) ? `${Math.round(v * 100)}%` : DASH;
}

/** Compact number for values that span many orders of magnitude (assays, raw model inputs). */
export function fmtValue(v: number | null | undefined): string {
  if (!isNum(v)) return DASH;
  const a = Math.abs(v);
  if (a === 0) return '0';
  if (a >= 1000) return v.toLocaleString('en-AU', { maximumFractionDigits: 0 });
  if (a >= 100) return v.toFixed(0);
  if (a >= 10) return v.toFixed(1);
  if (a >= 1) return v.toFixed(2);
  if (a >= 0.001) return v.toFixed(3);
  return v.toExponential(1);
}

export function fmtLatLon(lat: number, lon: number, digits = 5): string {
  return `${lat.toFixed(digits)}, ${lon.toFixed(digits)}`;
}

/** "confirmed_deposit" -> "Confirmed deposit" */
export function humanise(text: string | null | undefined): string {
  if (!text) return DASH;
  const s = String(text).replace(/_/g, ' ').trim();
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : DASH;
}

/** Lists read back from the map arrive as JSON text. This returns a real list either way. */
export function asList<T>(v: unknown): T[] {
  if (Array.isArray(v)) return v as T[];
  if (typeof v === 'string' && v.startsWith('[')) {
    try {
      const parsed: unknown = JSON.parse(v);
      return Array.isArray(parsed) ? (parsed as T[]) : [];
    } catch {
      return [];
    }
  }
  return [];
}

export type ParsedLatLon =
  | { ok: true; lat: number; lon: number; swapped: boolean }
  | { ok: false; message: string };

const LATLON_HELP = 'Type latitude, then longitude, in decimal degrees. Example: -30.75, 121.47';

/**
 * Reads "lat, lon" in decimal degrees. Also accepts a space or semicolon between the numbers and
 * N/S/E/W letters ("30.75S 121.47E"). If the first number cannot be a latitude but the second can,
 * the two are swapped and `swapped` is set so the caller can say so.
 */
export function parseLatLon(text: string): ParsedLatLon {
  const cleaned = text
    .trim()
    .replace(/[\u2212\u2013]/g, '-')
    .replace(/\u00b0/g, ' ');
  if (!cleaned) return { ok: false, message: LATLON_HELP };

  const found = [...cleaned.matchAll(/([+-]?\d+(?:\.\d+)?)\s*([NSEW])?/gi)];
  const leftover = cleaned.replace(/([+-]?\d+(?:\.\d+)?)\s*([NSEW])?/gi, '').replace(/[\s,;]/g, '');
  if (found.length !== 2 || leftover) return { ok: false, message: LATLON_HELP };

  const parts = found.map((m) => {
    const letter = m[2]?.toUpperCase();
    let value = Number(m[1]);
    if (letter === 'S' || letter === 'W') value = -Math.abs(value);
    const axis = letter === 'N' || letter === 'S' ? 'lat' : letter === 'E' || letter === 'W' ? 'lon' : null;
    return { value, axis };
  });
  const [a, b] = parts as [(typeof parts)[number], (typeof parts)[number]];

  let lat = a.value;
  let lon = b.value;
  let swapped = false;
  if (a.axis === 'lon' || b.axis === 'lat') {
    if (a.axis === b.axis) return { ok: false, message: LATLON_HELP };
    [lat, lon] = [b.value, a.value];
  } else if (!a.axis && !b.axis && Math.abs(a.value) > 90 && Math.abs(b.value) <= 90) {
    [lat, lon] = [b.value, a.value];
    swapped = true;
  }

  if (Math.abs(lat) > 90) return { ok: false, message: 'Latitude must be between -90 and 90.' };
  if (Math.abs(lon) > 180) return { ok: false, message: 'Longitude must be between -180 and 180.' };
  return { ok: true, lat, lon, swapped };
}

export function clampBBox(b: BBox): BBox {
  return [Math.max(-180, b[0]), Math.max(-85, b[1]), Math.min(180, b[2]), Math.min(85, b[3])];
}

/** A lon/lat box reaching `halfMetres` from a point in each direction. */
export function bboxAround(lon: number, lat: number, halfMetres: number): BBox {
  const dLat = halfMetres / 111_320;
  const dLon = halfMetres / (111_320 * Math.max(0.01, Math.cos((lat * Math.PI) / 180)));
  return [lon - dLon, lat - dLat, lon + dLon, lat + dLat];
}

export function isBBox(v: unknown): v is BBox {
  return Array.isArray(v) && v.length === 4 && v.every(isNum) && v[0] <= v[2] && v[1] <= v[3];
}
