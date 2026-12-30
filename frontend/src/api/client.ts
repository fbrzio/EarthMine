/** Small fetch client for the Earthmine API. Every call takes an AbortSignal so stale requests can be dropped. */
import type {
  Analysis,
  ApiErrorBody,
  BBox,
  CellCollection,
  CellDetail,
  CellsQuery,
  DepositCollection,
  DepositsQuery,
  DrillholeCollection,
  DrillholesQuery,
  ExportLink,
  GeochemCollection,
  GeochemQuery,
  GeologyFaultCollection,
  GeologyUnitCollection,
  LayersResponse,
  Meta,
  RegionInfo,
  TargetCollection,
  TargetFeature,
  TargetsQuery,
  TenementCollection,
} from './types';
import { region } from '../region';

export type ApiErrorKind = 'network' | 'unavailable' | 'not_found' | 'bad_request' | 'server';

export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  /** HTTP status, or 0 when no answer came back. */
  readonly status: number;

  constructor(kind: ApiErrorKind, status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.kind = kind;
    this.status = status;
  }
}

type ParamValue = string | number | boolean | null | undefined;
type Params = Record<string, ParamValue>;

export function bboxParam(bbox: BBox | undefined): string | undefined {
  return bbox ? bbox.map((v) => v.toFixed(5)).join(',') : undefined;
}

export function apiUrl(path: string, params?: Params): string {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value !== undefined && value !== null && value !== '') query.set(key, String(value));
  }
  const qs = query.toString();
  return `${region().api}${path}${qs ? `?${qs}` : ''}`;
}

/** Pulls a readable message out of an error body, whatever shape the server used. */
function messageFromBody(body: unknown): string | null {
  if (typeof body === 'string') return body.trim() || null;
  if (!body || typeof body !== 'object') return null;
  const b = body as ApiErrorBody;
  if (typeof b.detail === 'string') return b.detail;
  if (Array.isArray(b.detail)) {
    const parts = b.detail
      .map((d) => (d && typeof d === 'object' && 'msg' in d ? String((d as { msg: unknown }).msg) : null))
      .filter((s): s is string => Boolean(s));
    if (parts.length) return parts.join('; ');
  }
  if (b.detail && typeof b.detail === 'object' && 'message' in b.detail) {
    return String((b.detail as { message: unknown }).message);
  }
  if (typeof b.message === 'string') return b.message;
  if (typeof b.error === 'string') return b.error;
  return null;
}

const NOT_ANSWERING = 'The Earthmine API is not answering. Check that it is running, then try again.';

async function errorFromResponse(res: Response): Promise<ApiError> {
  let detail: string | null = null;
  try {
    const text = await res.text();
    const isJson = (res.headers.get('content-type') ?? '').includes('json');
    detail = isJson ? messageFromBody(JSON.parse(text)) : null;
  } catch {
    detail = null;
  }
  const s = res.status;
  if (s === 503) return new ApiError('unavailable', s, detail ?? 'This data is not ready yet.');
  if (s === 404) return new ApiError('not_found', s, detail ?? 'Nothing was found for this request.');
  if (s === 400 || s === 422) return new ApiError('bad_request', s, detail ?? 'The API did not accept this request.');
  // A dev proxy answers 500/502/504 with an empty body when the API itself is down.
  if (!detail && (s === 500 || s === 502 || s === 504)) return new ApiError('network', s, NOT_ANSWERING);
  return new ApiError('server', s, detail ?? `The API reported an error (HTTP ${s}).`);
}

export function toApiError(err: unknown): ApiError {
  if (err instanceof ApiError) return err;
  return new ApiError('network', 0, NOT_ANSWERING);
}

export function isAbort(err: unknown): boolean {
  return err instanceof DOMException && err.name === 'AbortError';
}

/* ---------- "Something is loading" for the thin progress line under the top bar ---------- */

let pending = 0;
const busyListeners = new Set<(pending: number) => void>();

function track<T>(work: Promise<T>): Promise<T> {
  pending += 1;
  for (const fn of busyListeners) fn(pending);
  const done = () => {
    pending -= 1;
    for (const fn of busyListeners) fn(pending);
  };
  work.then(done, done);
  return work;
}

/** Calls `fn` with the number of requests in flight, now and whenever it changes. Returns the unsubscribe. */
export function onBusy(fn: (pending: number) => void): () => void {
  busyListeners.add(fn);
  fn(pending);
  return () => {
    busyListeners.delete(fn);
  };
}

function getJson<T>(path: string, params: Params | undefined, signal?: AbortSignal): Promise<T> {
  return track(request<T>(apiUrl(path, params), { signal, headers: { Accept: 'application/json' } }));
}

async function request<T>(url: string, init: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(url, init);
  } catch (err) {
    if (isAbort(err)) throw err;
    throw new ApiError('network', 0, NOT_ANSWERING);
  }
  if (!res.ok) throw await errorFromResponse(res);
  try {
    return (await res.json()) as T;
  } catch (err) {
    if (isAbort(err)) throw err;
    throw new ApiError('server', res.status, 'The API sent an answer that could not be read.');
  }
}

export const api = {
  /** Always asked of the main address: it lists every country the server holds. */
  regions: (signal?: AbortSignal) =>
    track(request<RegionInfo[]>('/api/regions', { signal, headers: { Accept: 'application/json' } })),

  meta: (signal?: AbortSignal) => getJson<Meta>('/meta', undefined, signal),

  layers: (signal?: AbortSignal) => getJson<LayersResponse>('/layers', undefined, signal),

  /** URL of the PNG for a raster layer (already warped to web mercator by the API). */
  layerImageUrl: (id: string) => apiUrl(`/layers/${encodeURIComponent(id)}/image.png`),

  cells: (q: CellsQuery, signal?: AbortSignal) =>
    getJson<CellCollection>(
      '/cells',
      { bbox: bboxParam(q.bbox), min_score: q.min_score, max_uncertainty: q.max_uncertainty, limit: q.limit },
      signal,
    ),

  cell: (cellId: number, signal?: AbortSignal) =>
    getJson<CellDetail>(`/cells/${encodeURIComponent(String(cellId))}`, undefined, signal),

  targets: (q: TargetsQuery, signal?: AbortSignal) =>
    getJson<TargetCollection>(
      '/targets',
      { bbox: bboxParam(q.bbox), min_score: q.min_score, max_uncertainty: q.max_uncertainty, kind: q.kind },
      signal,
    ),

  target: (targetId: string, signal?: AbortSignal) =>
    getJson<TargetFeature>(`/targets/${encodeURIComponent(targetId)}`, undefined, signal),

  deposits: (q: DepositsQuery, signal?: AbortSignal) =>
    getJson<DepositCollection>(
      '/deposits',
      { bbox: bboxParam(q.bbox), record_class: q.record_class, commodity: q.commodity },
      signal,
    ),

  geochem: (q: GeochemQuery, signal?: AbortSignal) =>
    getJson<GeochemCollection>('/geochem', { bbox: bboxParam(q.bbox), element: q.element }, signal),

  drillholes: (q: DrillholesQuery, signal?: AbortSignal) =>
    getJson<DrillholeCollection>('/drillholes', { bbox: bboxParam(q.bbox), limit: q.limit }, signal),

  /** `zoom` lets the API leave out detail too small to see, so the reply is several times smaller. */
  geologyUnits: (bbox: BBox, zoom: number, signal?: AbortSignal) =>
    getJson<GeologyUnitCollection>('/geology', { layer: 'units', bbox: bboxParam(bbox), zoom }, signal),

  geologyFaults: (bbox: BBox, zoom: number, signal?: AbortSignal) =>
    getJson<GeologyFaultCollection>('/geology', { layer: 'faults', bbox: bboxParam(bbox), zoom }, signal),

  tenements: (bbox: BBox | undefined, zoom: number, signal?: AbortSignal) =>
    getJson<TenementCollection>('/tenements', { bbox: bboxParam(bbox), zoom }, signal),

  /** Sends a file of the user's own locations or areas and gets the model's reading of them back. */
  analyse: (file: File, signal?: AbortSignal) =>
    track(
      request<Analysis>(apiUrl('/analyse', { filename: file.name }), {
        method: 'POST',
        body: file,
        signal,
        headers: { Accept: 'application/json', 'Content-Type': 'application/octet-stream' },
      }),
    ),
};

/** Plain download links. The API builds the files. */
export function exportLinks(): ExportLink[] {
  const r = region();
  const prefix = r.id === 'wa' ? '' : `${r.id}_`;
  const link = (id: string, label: string, path: string, filename: string): ExportLink => ({
    id,
    label,
    href: apiUrl(`/export/${path}`),
    filename: `${prefix}${filename}`,
  });
  return [
    link('targets_csv', 'Targets, CSV', 'targets.csv', 'targets.csv'),
    link('targets_geojson', 'Targets, GeoJSON', 'targets.geojson', 'targets.geojson'),
    link('targets_parquet', 'Targets, GeoParquet', 'targets.parquet', 'targets.parquet'),
    link('prospectivity_tif', 'Prospectivity map, GeoTIFF', 'prospectivity.tif', 'prospectivity.tif'),
    link('report_pdf', 'Summary report, PDF', 'report.pdf', 'report.pdf'),
  ];
}

export function targetPdfUrl(targetId: string): string {
  return apiUrl(`/export/targets/${encodeURIComponent(targetId)}.pdf`);
}
