import { type DragEvent, lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { FeatureCollection } from 'geojson';
import { api, type ApiError, isAbort, onBusy, toApiError } from './api/client';
import type { BBox, CellFeature, CellProperties, RasterLayerInfo, RegionInfo, TargetFeature } from './api/types';
import { CompareTray } from './components/CompareTray';
import { DetailPanel } from './components/DetailPanel';
import { ExportMenu } from './components/ExportMenu';
import { FiltersPanel } from './components/FiltersPanel';
import { GoToBox } from './components/GoToBox';
import { LayersPanel } from './components/LayersPanel';
import { MapLegend } from './components/MapLegend';
import { RegionPanel } from './components/RegionPanel';
import { Sidebar, type SidebarTab } from './components/Sidebar';
import { TargetList } from './components/TargetList';
import { UploadPanel } from './components/UploadPanel';
import { type ApiState, useApi } from './hooks/useApi';
import { useDebounced } from './hooks/useDebounced';
import { bboxAround, fmtInt, isBBox, isNum } from './lib/format';
import {
  BACKGROUND_LAYERS,
  LAYER_FILE,
  type BasemapId,
  MAX_COMPARE,
  MAX_UNCERTAINTY,
  RANKING_IDS,
  RASTER_DEFAULT_ON,
  RASTER_DEFAULT_OPACITY,
  VECTOR_LAYER_BY_ID,
  VECTOR_LAYERS,
  type VectorLayerId,
} from './map/config';
import { isHome, ranksPerArea, region, targetWord } from './region';
import { hitKindLabel, hitName, type MapHit } from './map/describe';
import type { MapClick, MapHandle, RasterState, VectorData, ViewState } from './map/MapView';
import type { Filters, LayerStatus, LonLatPoint, Selection, Upload } from './state';

// The map library is by far the largest part of the app. Loading it as its own file lets the page frame,
// the panels and the first data requests start without waiting for it.
const MapView = lazy(() => import('./map/MapView').then((m) => ({ default: m.MapView })));

/** The fixed disclaimer. /api/meta sends the same text; this copy keeps the footer filled if the API is down. */
const DISCLAIMER =
  'Relative prospectivity ranking for research. Not a probability of discovery, a resource estimate or drilling advice.';

const DEFAULT_FILTERS: Filters = { minScore: 0, maxUncertainty: MAX_UNCERTAINTY, kind: 'both' };

const DEFAULT_VECTOR_ON = Object.fromEntries(VECTOR_LAYERS.map((l) => [l.id, l.defaultOn])) as Record<
  VectorLayerId,
  boolean
>;

function defaultRaster(id: string): RasterState {
  return { visible: RASTER_DEFAULT_ON.includes(id), opacity: RASTER_DEFAULT_OPACITY };
}

function count(n: number): string {
  return n.toLocaleString('en-AU');
}

/** A short line for a failed request. The banner already explains a dead API, so this stays brief. */
function errorStatus(error: ApiError, notReady: string): LayerStatus {
  if (error.kind === 'network') return { tone: 'error', text: 'No answer from the API.' };
  if (error.kind === 'unavailable') return { tone: 'warn', text: `${notReady} ${error.message}` };
  return { tone: 'error', text: error.message };
}

/** One line under a layer switch: zoom hint, loading, error, or how many items are shown. */
function vectorStatus(
  id: VectorLayerId,
  on: boolean,
  zoom: number | null,
  state: ApiState<{ features: unknown[]; truncated?: boolean }>,
  scope = 'in view',
): LayerStatus | null {
  if (!on) return null;
  const minZoom = VECTOR_LAYER_BY_ID[id].minZoom;
  if (zoom !== null && zoom < minZoom) {
    return {
      tone: 'warn',
      text: `Zoom in to see this layer. It loads from zoom ${minZoom}; the map is at zoom ${zoom.toFixed(1)}.`,
    };
  }
  if (state.error) return errorStatus(state.error, 'Not ready yet.');
  if (!state.data) return state.loading ? { tone: 'muted', text: 'Loading\u2026' } : null;
  const n = Array.isArray(state.data.features) ? state.data.features.length : 0;
  if (state.data.truncated) {
    return id === 'cells'
      ? { tone: 'warn', text: `Showing the ${count(n)} best cells in view. Zoom in or raise the minimum to see the rest.` }
      : { tone: 'warn', text: `Showing the first ${count(n)} in view. Zoom in to see the rest.` };
  }
  if (n === 0) return { tone: 'muted', text: `None ${scope}.` };
  return { tone: 'muted', text: `${count(n)} ${scope}${state.loading ? ', updating\u2026' : ''}` };
}

interface WideBox {
  bbox: BBox;
  /** Whole zoom level the box was made for. */
  zoom: number;
  key: string;
}

/** How far past the screen edge data is loaded, as a share of the screen's width and height. */
const WIDE_MARGIN = 0.4;

/**
 * A box wider than the map view. It stays the same while the view is inside it and the whole zoom level is
 * unchanged, so panning a little or zooming a fraction does not start a new request.
 */
function useWideBox(bbox: BBox | undefined, zoom: number | null): WideBox | null {
  const [box, setBox] = useState<WideBox | null>(null);
  if (!bbox || zoom === null) return box;
  const level = Math.floor(zoom);
  const fits =
    box !== null &&
    box.zoom === level &&
    box.bbox[0] <= bbox[0] &&
    box.bbox[1] <= bbox[1] &&
    box.bbox[2] >= bbox[2] &&
    box.bbox[3] >= bbox[3];
  if (fits) return box;
  // The view left the box (or the zoom level changed): make a new one now, so no request uses the old box.
  const dx = (bbox[2] - bbox[0]) * WIDE_MARGIN;
  const dy = (bbox[3] - bbox[1]) * WIDE_MARGIN;
  const wide: BBox = [
    Math.max(-180, bbox[0] - dx),
    Math.max(-90, bbox[1] - dy),
    Math.min(180, bbox[2] + dx),
    Math.min(90, bbox[3] + dy),
  ];
  const next = { bbox: wide, zoom: level, key: `${wide.map((v) => v.toFixed(4)).join(',')}|z${level}` };
  setBox(next);
  return next;
}

function nearestCell(features: CellFeature[], lon: number, lat: number): CellFeature | null {
  const k = Math.cos((lat * Math.PI) / 180);
  let best: CellFeature | null = null;
  let bestD = Number.POSITIVE_INFINITY;
  for (const f of features) {
    const c = f.geometry?.coordinates;
    if (!c || !isNum(c[0]) || !isNum(c[1])) continue;
    const d = ((c[0] - lon) * k) ** 2 + (c[1] - lat) ** 2;
    if (d < bestD) {
      best = f;
      bestD = d;
    }
  }
  return best;
}

/** West, south, east, north of everything in one upload, or null when it holds no positions. */
function uploadBounds(u: Upload): [number, number, number, number] | null {
  let w = Infinity;
  let s = Infinity;
  let e = -Infinity;
  let n = -Infinity;
  const visit = (c: unknown) => {
    if (!Array.isArray(c)) return;
    if (isNum(c[0]) && isNum(c[1])) {
      w = Math.min(w, c[0]);
      e = Math.max(e, c[0]);
      s = Math.min(s, c[1]);
      n = Math.max(n, c[1]);
    } else for (const part of c) visit(part);
  };
  for (const f of u.analysis.points?.features ?? []) visit(f.geometry.coordinates);
  for (const f of u.analysis.areas?.features ?? []) visit(f.geometry.coordinates);
  if (!Number.isFinite(w)) return null;
  const pad = Math.max(0.01, (e - w) * 0.05, (n - s) * 0.05);
  return [w - pad, s - pad, e + pad, n + pad];
}

function cellFromHit(hit: MapHit): CellProperties | null {
  const p = hit.properties;
  if (!isNum(p.cell_id) || !isNum(p.score)) return null;
  return {
    cell_id: p.cell_id,
    score: p.score,
    uncertainty: isNum(p.uncertainty) ? p.uncertainty : null,
    ood_share: isNum(p.ood_share) ? p.ood_share : null,
    coverage: isNum(p.coverage) ? p.coverage : null,
  };
}

interface RegionAppProps {
  regions: RegionInfo[];
  onRegion: (id: string) => void;
}

/** Everything for one country. It is built anew when the country changes, so nothing is carried over. */
export function RegionApp({ regions, onRegion }: RegionAppProps) {
  const [reload, setReload] = useState(0);
  const meta = useApi('meta', (s) => api.meta(s), reload);
  const layers = useApi('layers', (s) => api.layers(s), reload);

  const [basemap, setBasemap] = useState<BasemapId>('satellite');
  const [rasterOverrides, setRasterOverrides] = useState<Record<string, RasterState>>({});
  const [rasterErrors, setRasterErrors] = useState<Record<string, boolean>>({});
  const [vectorOn, setVectorOn] = useState(DEFAULT_VECTOR_ON);
  const [element, setElement] = useState('au');
  const [filters, setFilters] = useState<Filters>(DEFAULT_FILTERS);
  const [onlyInView, setOnlyInView] = useState(false);
  const [view, setView] = useState<ViewState | null>(null);
  const [selection, setSelection] = useState<Selection | null>(null);
  const [compare, setCompare] = useState<TargetFeature[]>([]);
  const [gotoPoint, setGotoPoint] = useState<LonLatPoint | null>(null);
  const [tab, setTab] = useState<SidebarTab>('layers');
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [actionError, setActionError] = useState<string | null>(null);

  const [uploads, setUploads] = useState<Upload[]>([]);
  const [uploadBusy, setUploadBusy] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const uploadId = useRef(0);
  useEffect(() => onBusy((n) => setBusy(n > 0)), []);

  const mapRef = useRef<MapHandle>(null);
  const cellRequest = useRef<AbortController | null>(null);

  /* ---------- Model maps ---------- */
  const rasterLayers: RasterLayerInfo[] = useMemo(
    () => (Array.isArray(layers.data) ? layers.data.filter((l) => l && typeof l.id === 'string') : []),
    [layers.data],
  );
  const rasterState = useMemo(() => {
    const out: Record<string, RasterState> = {};
    for (const l of rasterLayers) out[l.id] = rasterOverrides[l.id] ?? defaultRaster(l.id);
    return out;
  }, [rasterLayers, rasterOverrides]);

  const setRaster = useCallback((id: string, patch: Partial<RasterState>) => {
    setRasterOverrides((prev) => {
      const next = { ...prev, [id]: { ...(prev[id] ?? defaultRaster(id)), ...patch } };
      // Two rankings of the same land in the same colours would blend into a map of neither: show one at a time.
      if (patch.visible && RANKING_IDS.includes(id)) {
        for (const other of RANKING_IDS) {
          if (other !== id) next[other] = { ...(prev[other] ?? defaultRaster(other)), visible: false };
        }
      }
      return next;
    });
  }, []);

  let rasterNotice: LayerStatus | null = null;
  if (layers.error) {
    rasterNotice = errorStatus(layers.error, 'The model maps are not ready yet.');
  } else if (!layers.data) {
    rasterNotice = layers.loading ? { tone: 'muted', text: 'Loading the model maps\u2026' } : null;
  } else if (rasterLayers.length === 0) {
    rasterNotice = {
      tone: 'muted',
      text: 'The model has not written any maps yet. They will be listed here once it has.',
    };
  }

  /* ---------- Filters and data for the current view ---------- */
  const q = useDebounced(filters, 350);
  const minScore = q.minScore > 0 ? q.minScore : undefined;
  const maxUncertainty = q.maxUncertainty < MAX_UNCERTAINTY ? q.maxUncertainty : undefined;
  const kind = q.kind === 'both' ? undefined : q.kind;
  const filtersActive =
    filters.minScore > 0 || filters.maxUncertainty < MAX_UNCERTAINTY || filters.kind !== 'both';

  const bbox = view?.bbox;
  const zoom = view?.zoom ?? null;
  const bboxKey = bbox ? bbox.map((v) => v.toFixed(4)).join(',') : '';

  /** Request name for a layer that follows the map view, or null when it should not load. */
  function viewKey(id: VectorLayerId, extra = ''): string | null {
    if (!vectorOn[id] || !bbox || zoom === null || zoom < VECTOR_LAYER_BY_ID[id].minZoom) return null;
    return `${id}|${bboxKey}|${extra}`;
  }

  // Shapes and samples load for a box wider than the screen, at the detail of the current zoom level.
  // Small moves stay inside that box, so they ask the server for nothing.
  const wide = useWideBox(bbox, zoom);
  function wideKey(id: VectorLayerId, extra = ''): string | null {
    if (!vectorOn[id] || !wide || zoom === null || zoom < VECTOR_LAYER_BY_ID[id].minZoom) return null;
    return `${id}|${wide.key}|${extra}`;
  }

  // Targets always load: the ranked list needs them even when the map layer is off.
  const targetsKey = onlyInView
    ? bbox
      ? `targets|${minScore}|${maxUncertainty}|${kind}|${bboxKey}`
      : null
    : `targets|${minScore}|${maxUncertainty}|${kind}|all`;
  const targets = useApi(
    targetsKey,
    (s) => api.targets({ bbox: onlyInView ? bbox : undefined, min_score: minScore, max_uncertainty: maxUncertainty, kind }, s),
    reload,
  );
  // Known gold is one fixed list: it loads once for the whole map and is never asked for again.
  const deposits = useApi(vectorOn.deposits ? 'deposits|all' : null, (s) => api.deposits({}, s), reload);
  const cells = useApi(
    viewKey('cells', `${minScore}|${maxUncertainty}`),
    (s) => api.cells({ bbox, min_score: minScore, max_uncertainty: maxUncertainty }, s),
    reload,
  );
  const geochem = useApi(wideKey('geochem', element), (s) => api.geochem({ bbox: wide!.bbox, element }, s), reload);
  const drillholes = useApi(viewKey('drillholes'), (s) => api.drillholes({ bbox: bbox!, limit: 5000 }, s), reload);
  const units = useApi(wideKey('units'), (s) => api.geologyUnits(wide!.bbox, wide!.zoom, s), reload);
  const faults = useApi(wideKey('faults'), (s) => api.geologyFaults(wide!.bbox, wide!.zoom, s), reload);
  const tenements = useApi(wideKey('tenements'), (s) => api.tenements(wide!.bbox, wide!.zoom, s), reload);

  const data: VectorData = useMemo(
    () => ({
      targets: targets.data,
      deposits: deposits.data,
      cells: cells.data,
      geochem: geochem.data,
      drillholes: drillholes.data,
      units: units.data,
      faults: faults.data,
      tenements: tenements.data,
    }),
    [targets.data, deposits.data, cells.data, geochem.data, drillholes.data, units.data, faults.data, tenements.data],
  );

  const statuses: Record<VectorLayerId, LayerStatus | null> = {
    targets: vectorStatus('targets', vectorOn.targets, zoom, targets, onlyInView ? 'in view' : 'match the filters'),
    deposits: vectorStatus('deposits', vectorOn.deposits, zoom, deposits, 'on the map'),
    cells: vectorStatus('cells', vectorOn.cells, zoom, cells),
    geochem: vectorStatus('geochem', vectorOn.geochem, zoom, geochem, 'in and around the view'),
    drillholes: vectorStatus('drillholes', vectorOn.drillholes, zoom, drillholes),
    units: vectorStatus('units', vectorOn.units, zoom, units, 'in and around the view'),
    faults: vectorStatus('faults', vectorOn.faults, zoom, faults, 'in and around the view'),
    tenements: vectorStatus('tenements', vectorOn.tenements, zoom, tenements, 'in and around the view'),
  };

  const targetFeatures = targets.data && Array.isArray(targets.data.features) ? targets.data.features : null;
  const targetsRef = useRef<TargetFeature[] | null>(null);
  useEffect(() => {
    targetsRef.current = targetFeatures;
  });

  /* ---------- Selection ---------- */
  const select = useCallback((next: Selection | null) => {
    cellRequest.current?.abort();
    cellRequest.current = null;
    setActionError(null);
    setSelection(next);
  }, []);

  const zoomToTarget = useCallback((feature: TargetFeature) => {
    const p = feature.properties;
    if (isBBox(p.bbox)) mapRef.current?.fitBBox(p.bbox, 13);
    else if (isNum(p.lon) && isNum(p.lat)) mapRef.current?.flyTo(p.lon, p.lat, 11);
  }, []);

  const pickTarget = useCallback(
    (feature: TargetFeature) => {
      select({ type: 'target', feature, click: null, also: [] });
      zoomToTarget(feature);
    },
    [select, zoomToTarget],
  );

  const showTargetById = useCallback(
    async (targetId: string, click: LonLatPoint | null, also: MapHit[]) => {
      const known = targetsRef.current?.find((f) => f.properties.target_id === targetId);
      if (known) {
        select({ type: 'target', feature: known, click, also });
        return;
      }
      try {
        const feature = await api.target(targetId);
        select({ type: 'target', feature, click, also });
      } catch (err) {
        setActionError(`Target ${targetId} could not be loaded. ${toApiError(err).message}`);
      }
    },
    [select],
  );

  const cellM = meta.data?.cell_m;
  const inspectCell = useCallback(
    async (lon: number, lat: number, also: MapHit[], known?: CellProperties | null) => {
      select(null);
      const ctrl = new AbortController();
      cellRequest.current = ctrl;
      const base = { type: 'cell' as const, lon, lat, also, detail: null, message: null };
      let summary: CellProperties | null = known ?? null;
      let at = { lon, lat };
      setSelection({ ...base, status: 'loading', summary });
      try {
        if (!summary) {
          // Ask for the cells around the click and keep the closest centre.
          const half = (isNum(cellM) && cellM > 0 ? cellM : 500) * 0.75;
          const found = await api.cells({ bbox: bboxAround(lon, lat, half), limit: 25 }, ctrl.signal);
          const nearest = nearestCell(Array.isArray(found.features) ? found.features : [], lon, lat);
          if (!nearest) {
            setSelection({ ...base, status: 'none', summary: null });
            return;
          }
          summary = nearest.properties;
          at = { lon: nearest.geometry.coordinates[0]!, lat: nearest.geometry.coordinates[1]! };
          setSelection({ ...base, ...at, status: 'loading', summary });
        }
        try {
          const detail = await api.cell(summary.cell_id, ctrl.signal);
          if (isNum(detail.lon) && isNum(detail.lat)) at = { lon: detail.lon, lat: detail.lat };
          setSelection({ ...base, ...at, status: 'ready', summary, detail });
        } catch (err) {
          if (isAbort(err) || ctrl.signal.aborted) return;
          setSelection({
            ...base,
            ...at,
            status: 'ready',
            summary,
            message: `The evidence for this cell could not be loaded. ${toApiError(err).message}`,
          });
        }
      } catch (err) {
        if (isAbort(err) || ctrl.signal.aborted) return;
        const e: ApiError = toApiError(err);
        setSelection({
          ...base,
          status: 'error',
          summary: null,
          message: e.kind === 'unavailable' ? `Model cells are not ready yet. ${e.message}` : e.message,
        });
      }
    },
    [select, cellM],
  );

  const cellPick = RANKING_IDS.some((id) => rasterState[id]?.visible) || vectorOn.cells;

  const onMapClick = useCallback(
    (click: MapClick) => {
      const point = { lon: click.lon, lat: click.lat };
      const front = click.hits.find((h) => !BACKGROUND_LAYERS.includes(h.layer));
      const background = click.hits.filter((h) => BACKGROUND_LAYERS.includes(h.layer));
      if (front) {
        const also = click.hits.filter((h) => h !== front);
        if (front.layer === 'targets') {
          void showTargetById(String(front.properties.target_id ?? ''), point, also);
        } else if (front.layer === 'cells') {
          void inspectCell(click.lon, click.lat, also, cellFromHit(front));
        } else {
          select({ type: 'record', hit: front, ...point, also });
        }
        return;
      }
      if (cellPick) {
        void inspectCell(click.lon, click.lat, background);
        return;
      }
      const first = background[0];
      if (first) select({ type: 'record', hit: first, ...point, also: background.slice(1) });
    },
    [cellPick, inspectCell, select, showTargetById],
  );

  const onTargetBadge = useCallback(
    (targetId: string) => {
      void showTargetById(targetId, null, []);
    },
    [showTargetById],
  );

  const onRasterError = useCallback((layerId: string) => {
    setRasterErrors((prev) => (prev[layerId] ? prev : { ...prev, [layerId]: true }));
  }, []);

  /* ---------- Compare ---------- */
  const toggleCompare = useCallback((feature: TargetFeature) => {
    const id = feature.properties.target_id;
    setCompare((list) => {
      if (list.some((f) => f.properties.target_id === id)) return list.filter((f) => f.properties.target_id !== id);
      return list.length >= MAX_COMPARE ? list : [...list, feature];
    });
  }, []);
  const compareIds = useMemo(() => compare.map((f) => f.properties.target_id), [compare]);

  /* ---------- Go to coordinates ---------- */
  const goTo = useCallback((lat: number, lon: number) => {
    setGotoPoint({ lon, lat });
    mapRef.current?.flyTo(lon, lat, 12);
  }, []);

  /* ---------- Your data ---------- */
  const zoomToUpload = useCallback((u: Upload) => {
    const b = uploadBounds(u);
    if (b) mapRef.current?.fitBBox(b, 13);
  }, []);

  const analyseFile = useCallback(
    async (file: File) => {
      setTab('data');
      setSidebarOpen(true);
      setUploadError(null);
      setUploadBusy(file.name);
      try {
        const analysis = await api.analyse(file);
        uploadId.current += 1;
        const upload: Upload = { id: uploadId.current, analysis, visible: true };
        setUploads((list) => [upload, ...list]);
        zoomToUpload(upload);
      } catch (err) {
        const e = toApiError(err);
        setUploadError(e.kind === 'unavailable' ? `The model results are not ready yet. ${e.message}` : e.message);
      } finally {
        setUploadBusy(null);
      }
    },
    [zoomToUpload],
  );

  const userPoints: FeatureCollection | null = useMemo(() => {
    const features = uploads.filter((u) => u.visible).flatMap((u) => u.analysis.points?.features ?? []);
    return features.length ? { type: 'FeatureCollection', features } : null;
  }, [uploads]);
  const userAreas: FeatureCollection | null = useMemo(() => {
    const features = uploads.filter((u) => u.visible).flatMap((u) => u.analysis.areas?.features ?? []);
    return features.length ? { type: 'FeatureCollection', features } : null;
  }, [uploads]);

  const hasFiles = (e: DragEvent) => Array.from(e.dataTransfer.types).includes('Files');
  const onDragOver = (e: DragEvent) => {
    if (!hasFiles(e)) return;
    e.preventDefault();
    setDragging(true);
  };
  const onDrop = (e: DragEvent) => {
    if (!hasFiles(e)) return;
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) void analyseFile(file);
  };

  /* ---------- Things derived for display ---------- */
  const highlight: LonLatPoint | null =
    selection?.type === 'record' || (selection?.type === 'cell' && (selection.summary || selection.status === 'loading'))
      ? { lon: selection.lon, lat: selection.lat }
      : null;
  const selectedTargetId = selection?.type === 'target' ? selection.feature.properties.target_id : null;

  let announce = '';
  if (selection?.type === 'target') announce = `Showing ${targetWord()} ${selection.feature.properties.target_id}.`;
  else if (selection?.type === 'record') announce = `Showing ${hitKindLabel(selection.hit.layer)}: ${hitName(selection.hit)}.`;
  else if (selection?.type === 'cell' && selection.summary) announce = `Showing cell ${selection.summary.cell_id}.`;

  const exportUnavailable: Record<string, string> = {};
  if (meta.error && meta.error.kind !== 'unavailable') {
    for (const id of ['targets_csv', 'targets_geojson', 'targets_parquet', 'prospectivity_tif', 'report_pdf']) {
      exportUnavailable[id] = 'The API is not answering';
    }
  } else if (meta.data?.available) {
    if (meta.data.available.targets === false) {
      for (const id of ['targets_csv', 'targets_geojson', 'targets_parquet']) {
        exportUnavailable[id] = 'Targets are not ready yet';
      }
    }
    if (meta.data.available.predictions === false) {
      exportUnavailable.prospectivity_tif = 'The model map is not ready yet';
    }
  }

  const retry = () => {
    setRasterErrors({});
    setReload((n) => n + 1);
  };

  let banner = null;
  if (meta.error) {
    const down = meta.error.kind !== 'unavailable';
    banner = (
      <div className={`banner ${down ? 'banner-error' : 'banner-warn'}`} role="alert">
        <p>
          <strong>{down ? 'No answer from the API.' : 'The API data is not ready.'}</strong> {meta.error.message}
        </p>
        <button type="button" className="btn" onClick={retry}>
          Try again
        </button>
      </div>
    );
  } else if (meta.data?.available?.predictions === false) {
    banner = (
      <div className="banner banner-warn" role="status">
        <p>
          <strong>No model results yet.</strong> The model has not written its predictions, so there are no scores
          or targets to show. Public records can still be viewed.
        </p>
        <button type="button" className="btn" onClick={retry}>
          Check again
        </button>
      </div>
    );
  }

  const info = meta.data;
  const hiddenLayers = isHome()
    ? []
    : VECTOR_LAYERS.map((l) => l.id).filter((id) => LAYER_FILE[id] && !info?.available?.[LAYER_FILE[id]]);
  const extent = info && isBBox(info.bbox) ? info.bbox : null;
  const targetCount = targetFeatures ? targetFeatures.length : null;

  return (
    <div
      className="app"
      data-sidebar={sidebarOpen ? 'open' : 'closed'}
      data-detail={selection ? 'open' : 'closed'}
      onDragOver={onDragOver}
      onDragLeave={(e) => {
        if (e.currentTarget === e.target || !e.currentTarget.contains(e.relatedTarget as Node | null)) setDragging(false);
      }}
      onDrop={onDrop}
    >
      <div className="busy-bar" data-on={busy} aria-hidden="true" />
      {dragging && (
        <div className="drop-veil" aria-hidden="true">
          <p>Drop the file to get the prediction for it</p>
        </div>
      )}
      <header className="topbar">
        <button
          type="button"
          className="icon-btn sidebar-toggle"
          aria-expanded={sidebarOpen}
          aria-controls="sidebar"
          aria-label={sidebarOpen ? 'Hide the side panel' : 'Show the side panel'}
          onClick={() => setSidebarOpen((o) => !o)}
        >
          <span aria-hidden="true">{'\u2630'}</span>
        </button>
        <div className="brand">
          <svg className="brand-mark" viewBox="0 0 32 32" aria-hidden="true">
            <rect width="32" height="32" rx="7" fill="#161c25" />
            <path d="M5 23 12 11l5 7 3-4 7 9z" fill="#2f8f8a" />
            <path d="M12 11l5 7-2.4 5H5z" fill="#3fb8a6" />
            <circle cx="22.5" cy="9.5" r="3" fill="#f2c230" />
          </svg>
          <div>
            <h1>{info?.name || 'Earthmine'}</h1>
            <p className="brand-sub">Gold prospectivity map for research</p>
          </div>
        </div>
        {regions.length > 1 && (
          <label className="region-pick">
            <select
              aria-label="Country"
              title="Country"
              value={region().id} onChange={(e) => onRegion(e.target.value)}>
              {regions.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
        )}
        {info?.counts && (
          <dl className="topstats" aria-label="What the map holds">
            <div>
              <dt>Cells scored</dt>
              <dd className="num">{fmtInt(info.counts.cells)}</dd>
            </div>
            <div>
              <dt>{targetWord()}s</dt>
              <dd className="num">{fmtInt(info.counts.targets)}</dd>
            </div>
            <div>
              <dt>Known gold sites</dt>
              <dd className="num">{fmtInt(info.counts.deposits)}</dd>
            </div>
          </dl>
        )}
        {isHome() && info?.model_version && (
          <span className="chip chip-version" title="Version of the model that made these results">
            Model {info.model_version}
          </span>
        )}
        <div className="topbar-spacer" />
        <GoToBox hasMarker={gotoPoint !== null} onGo={goTo} onClear={() => setGotoPoint(null)} />
        <ExportMenu unavailable={exportUnavailable} />
      </header>

      <main className="workspace">
        <div id="sidebar" className="sidebar-slot" hidden={!sidebarOpen}>
          <Sidebar
            tab={tab}
            onTab={setTab}
            targetCount={targetCount}
            banner={banner}
            layers={
              <LayersPanel
                basemap={basemap}
                onBasemap={setBasemap}
                rasterLayers={rasterLayers}
                rasterState={rasterState}
                rasterErrors={rasterErrors}
                rasterNotice={rasterNotice}
                onRaster={setRaster}
                vectorOn={vectorOn}
                onVector={(id, on) => setVectorOn((prev) => ({ ...prev, [id]: on }))}
                vectorStatus={statuses}
                element={element}
                onElement={setElement}
                hidden={hiddenLayers}
                top={<RegionPanel onZoom={(b) => mapRef.current?.fitBBox(b, 13)} />}
              />
            }
            targets={
              <div className="panel-stack">
                <FiltersPanel
                  filters={filters}
                  onChange={setFilters}
                  onReset={() => setFilters(DEFAULT_FILTERS)}
                  active={filtersActive}
                />
                <section className="group" aria-labelledby="h-targets">
                  <div className="group-head">
                    <h2 id="h-targets">{targetWord()}s, ranked{ranksPerArea() ? ' inside each area' : ''}</h2>
                    {targets.loading && targetFeatures && <span className="muted small">updating&hellip;</span>}
                  </div>
                  <label className="check check-small">
                    <input type="checkbox" checked={onlyInView} onChange={(e) => setOnlyInView(e.target.checked)} />
                    <span>Only targets in the current map view</span>
                  </label>
                  <TargetList
                    targets={targetFeatures}
                    loading={targets.loading}
                    error={targets.error}
                    selectedId={selectedTargetId}
                    filtersActive={filtersActive || onlyInView}
                    onPick={pickTarget}
                  />
                </section>
              </div>
            }
            dataCount={uploads.length}
            data={
              <UploadPanel
                uploads={uploads}
                busy={uploadBusy}
                error={uploadError}
                onFile={(file) => void analyseFile(file)}
                onToggle={(id) => setUploads((list) => list.map((u) => (u.id === id ? { ...u, visible: !u.visible } : u)))}
                onRemove={(id) => setUploads((list) => list.filter((u) => u.id !== id))}
                onZoom={(id) => {
                  const u = uploads.find((x) => x.id === id);
                  if (u) zoomToUpload(u);
                }}
                onInspect={(lon, lat) => {
                  mapRef.current?.flyTo(lon, lat, 12);
                  void inspectCell(lon, lat, []);
                }}
                onTarget={(id) => void showTargetById(id, null, [])}
              />
            }
          />
        </div>

        <section className="stage" aria-label="Map">
          <Suspense
            fallback={
              <div className="map-wrap map-loading" role="status">
                <span className="spinner" aria-hidden="true" />
                <p>Loading the map&hellip;</p>
              </div>
            }
          >
          <MapView
            ref={mapRef}
            basemap={basemap}
            extent={extent}
            rasterLayers={rasterLayers}
            rasterState={rasterState}
            vectorOn={vectorOn}
            data={data}
            userPoints={userPoints}
            userAreas={userAreas}
            selectedTargetId={selectedTargetId}
            highlight={highlight}
            gotoPoint={gotoPoint}
            cellPick={cellPick}
            onViewChange={setView}
            onClick={onMapClick}
            onTargetBadge={onTargetBadge}
            onRasterError={onRasterError}
          >
            <MapLegend rasterLayers={rasterLayers} rasterState={rasterState} vectorOn={vectorOn} />
            {actionError && (
              <div className="map-toast" role="alert">
                <span>{actionError}</span>
                <button type="button" className="icon-btn" onClick={() => setActionError(null)} aria-label="Dismiss">
                  <span aria-hidden="true">&times;</span>
                </button>
              </div>
            )}
          </MapView>
          </Suspense>
          <CompareTray
            targets={compare}
            onPick={pickTarget}
            onRemove={(id) => setCompare((list) => list.filter((f) => f.properties.target_id !== id))}
            onClear={() => setCompare([])}
          />
        </section>

        {selection && (
          <DetailPanel
            selection={selection}
            compareIds={compareIds}
            onClose={() => select(null)}
            onToggleCompare={toggleCompare}
            onZoomToTarget={zoomToTarget}
            onInspectCell={(lon, lat) => void inspectCell(lon, lat, [])}
          />
        )}
      </main>

      <footer className="footer">
        <p className="disclaimer">{info?.disclaimer || DISCLAIMER}</p>
        {info && isNum(info.cell_m) && (
          <p className="footer-meta">
            {info.cell_m} m cells{info.crs ? `, ${info.crs}` : ''}
          </p>
        )}
      </footer>

      <p className="sr-only" role="status" aria-live="polite">
        {announce}
      </p>
    </div>
  );
}
