/**
 * The country on screen. The app is rebuilt from scratch when it changes (see main App), so these values are
 * fixed for as long as any panel is showing and can be read as plain variables.
 */
import type { BBox, RegionInfo } from './api/types';

/** Used until /api/regions answers, and when an older server does not know it. */
export const HOME_REGION: RegionInfo = {
  id: 'wa',
  name: 'Western Australia',
  method: 'model',
  method_name: 'AI model',
  register: 'the state register',
  note: null,
  areas: [],
  rock_classes: [],
  api: '/api',
};

let current: RegionInfo = HOME_REGION;

export function setRegion(next: RegionInfo): void {
  current = next;
}

export function region(): RegionInfo {
  return current;
}

/** True for the app's own country, whose files hold every measure (drilling, tenements, training range). */
export function isHome(): boolean {
  return current.id === HOME_REGION.id;
}

/** True when each study area is ranked by itself, so ranks from two areas cannot be compared. */
export function ranksPerArea(): boolean {
  return current.areas.length > 1;
}

/** True when the main score comes from the AI model and not from a written rule. */
export function isModel(): boolean {
  return current.method === 'model';
}

/** "AI target" for model output. A target made by a rule is never called AI. */
export function targetWord(): string {
  return isModel() ? 'AI target' : 'Target';
}

/** What the main map, targets and cells come from, for labels in brackets. */
export function outputWord(): string {
  return isModel() ? 'model output' : current.method_name;
}

/** Who ranked the land, for use in a sentence. */
export function scorer(): string {
  return isModel() ? 'model' : current.method_name;
}

/** Where the map opens: the first study area, or null for the whole extent. */
export function startBox(): BBox | null {
  return current.areas[0]?.bbox ?? null;
}

const PARAM = 'region';

export function regionFromAddress(): string | null {
  return new URLSearchParams(window.location.search).get(PARAM);
}

/** Keeps the country in the page address, so a reload or a shared link opens the same one. */
export function putRegionInAddress(id: string): void {
  const url = new URL(window.location.href);
  if (id === HOME_REGION.id) url.searchParams.delete(PARAM);
  else url.searchParams.set(PARAM, id);
  window.history.replaceState(null, '', url);
}
