import { type ReactNode, type Ref, useEffect, useImperativeHandle, useRef, useState } from 'react';
import {
  type AddLayerObject,
  AttributionControl,
  type ExpressionSpecification,
  type GeoJSONSource,
  Map as MapLibreMap,
  Marker,
  NavigationControl,
  type PointLike,
  ScaleControl,
  type StyleSpecification,
  setWorkerUrl,
} from 'maplibre-gl';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url';
import type { FeatureCollection } from 'geojson';
import { api } from '../api/client';
import type {
  BBox,
  CellCollection,
  DepositCollection,
  DrillholeCollection,
  GeochemCollection,
  GeologyFaultCollection,
  GeologyUnitCollection,
  RasterLayerInfo,
  RasterLegend,
  TargetCollection,
  TenementCollection,
} from '../api/types';
import { startBox, targetWord } from '../region';
import { clampBBox, fmtLatLon, isNum } from '../lib/format';
import {
  BACKGROUND_LAYERS,
  type BasemapId,
  COLORS,
  FALLBACK_SCORE_COLORS,
  HIT_LAYER,
  HIT_PRIORITY,
  ALL_LITH_CLASSES,
  LITH_OTHER_COLOR,
  MAP_LAYER_IDS,
  MAX_BADGES,
  OSM_ATTRIBUTION,
  OSM_TILES,
  PROSPECTIVITY_ID,
  RASTER_DRAW_ORDER,
  SATELLITE_ATTRIBUTION,
  SATELLITE_TILES,
  START_CENTER,
  START_ZOOM,
  VECTOR_DRAW_ORDER,
  type VectorLayerId,
} from './config';
import { describeHit, type MapHit } from './describe';

// The ES module build of MapLibre keeps its worker in a separate file. Tell it where the bundler put that file.
setWorkerUrl(workerUrl);

export interface ViewState {
  bbox: BBox;
  zoom: number;
}

export interface MapClick {
  lon: number;
  lat: number;
  /** Everything under the click, most important first, at most one per layer. */
  hits: MapHit[];
}

export interface MapHandle {
  flyTo: (lon: number, lat: number, minZoom?: number) => void;
  fitBBox: (bbox: BBox, maxZoom?: number) => void;
}

export interface RasterState {
  visible: boolean;
  opacity: number;
}

export interface VectorData {
  targets: TargetCollection | null;
  deposits: DepositCollection | null;
  cells: CellCollection | null;
  geochem: GeochemCollection | null;
  drillholes: DrillholeCollection | null;
  units: GeologyUnitCollection | null;
  faults: GeologyFaultCollection | null;
  tenements: TenementCollection | null;
}

interface MapViewProps {
  ref?: Ref<MapHandle>;
  basemap: BasemapId;
  /** Extent of the model from /api/meta. The map fits to it once. */
  extent: BBox | null;
  rasterLayers: RasterLayerInfo[];
  rasterState: Record<string, RasterState>;
  vectorOn: Record<VectorLayerId, boolean>;
  data: VectorData;
  /** The user's own uploaded locations and areas, drawn on top of everything else. */
  userPoints: FeatureCollection | null;
  userAreas: FeatureCollection | null;
  selectedTargetId: string | null;
  /** Position of the selected cell or record. */
  highlight: { lon: number; lat: number } | null;
  gotoPoint: { lon: number; lat: number } | null;
  /** True when a click on empty ground looks up the model cell there. */
  cellPick: boolean;
  onViewChange: (view: ViewState) => void;
  onClick: (click: MapClick) => void;
  onTargetBadge: (targetId: string) => void;
  onRasterError: (layerId: string) => void;
  children?: ReactNode;
}

const EMPTY: FeatureCollection = { type: 'FeatureCollection', features: [] };
/** Colour of the user's own data: orange, used for nothing else on the map. */
const USER_COLOR = '#ff9f43';
const USER_LAYERS = ['user-points-circle', 'user-areas-fill'];
const FIRST_VECTOR_LAYER = MAP_LAYER_IDS[VECTOR_DRAW_ORDER[0]!][0]!;
const HIT_LAYER_TO_VECTOR = Object.fromEntries(
  (Object.entries(HIT_LAYER) as [VectorLayerId, string][]).map(([vector, layer]) => [layer, vector]),
) as Record<string, VectorLayerId>;

function baseStyle(): StyleSpecification {
  return {
    version: 8,
    sources: {
      satellite: {
        type: 'raster',
        tiles: [SATELLITE_TILES],
        tileSize: 256,
        maxzoom: 18,
        attribution: SATELLITE_ATTRIBUTION,
      },
      osm: { type: 'raster', tiles: [OSM_TILES], tileSize: 256, maxzoom: 19, attribution: OSM_ATTRIBUTION },
    },
    layers: [
      { id: 'background', type: 'background', paint: { 'background-color': '#0b0e12' } },
      { id: 'base-satellite', type: 'raster', source: 'satellite' },
      { id: 'base-osm', type: 'raster', source: 'osm', layout: { visibility: 'none' } },
    ],
  };
}

const rank: ExpressionSpecification = ['coalesce', ['to-number', ['get', 'rank']], 9999];

function vectorLayers(): AddLayerObject[] {
  const lithColor = [
    'match',
    ['coalesce', ['get', 'lith_class'], ''],
    ...ALL_LITH_CLASSES.flatMap((c) => [c.id, c.color]),
    LITH_OTHER_COLOR,
  ] as unknown as ExpressionSpecification;

  return [
    // Geology: rock units
    {
      id: 'units-fill',
      type: 'fill',
      source: 'units',
      paint: { 'fill-color': lithColor, 'fill-opacity': 0.42 },
    },
    {
      id: 'units-line',
      type: 'line',
      source: 'units',
      paint: { 'line-color': '#0b0f14', 'line-opacity': 0.55, 'line-width': 0.6 },
    },
    // Tenements: a faint fill so the inside can be clicked, and a dashed white outline
    {
      id: 'tenements-fill',
      type: 'fill',
      source: 'tenements',
      filter: ['in', ['geometry-type'], ['literal', ['Polygon', 'MultiPolygon']]],
      paint: { 'fill-color': COLORS.tenement, 'fill-opacity': 0.03 },
    },
    {
      id: 'tenements-line',
      type: 'line',
      source: 'tenements',
      paint: { 'line-color': COLORS.tenement, 'line-opacity': 0.75, 'line-width': 1, 'line-dasharray': [3, 2] },
    },
    // Geology: faults and folds
    {
      id: 'faults-line',
      type: 'line',
      source: 'faults',
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: {
        'line-color': ['match', ['coalesce', ['get', 'structure_class'], ''], 'fold', COLORS.fold, COLORS.fault],
        'line-width': ['match', ['coalesce', ['get', 'structure_class'], ''], 'major_fault', 2.6, 'fold', 1, 1.4],
      },
    },
    // Model cells that pass the filters
    {
      id: 'cells-circle',
      type: 'circle',
      source: 'cells',
      paint: {
        'circle-color': scoreColor(undefined),
        'circle-radius': ['interpolate', ['exponential', 2], ['zoom'], 7, 1.4, 10, 2.6, 12, 7, 14, 26],
        'circle-opacity': 0.85,
        'circle-stroke-color': '#0b0f14',
        'circle-stroke-width': ['interpolate', ['linear'], ['zoom'], 9, 0, 11, 0.6],
      },
    },
    // AI targets: fill by rank, cyan solid outline for greenfield, magenta dashed outline for extension
    {
      id: 'targets-fill',
      type: 'fill',
      source: 'targets',
      paint: {
        'fill-color': ['match', ['get', 'kind'], 'extension', COLORS.extension, COLORS.greenfield],
        'fill-opacity': ['interpolate', ['linear'], rank, 1, 0.42, 10, 0.3, 50, 0.17, 200, 0.09],
      },
    },
    {
      id: 'targets-casing',
      type: 'line',
      source: 'targets',
      layout: { 'line-join': 'round' },
      paint: {
        'line-color': COLORS.casing,
        'line-opacity': 0.7,
        'line-width': ['interpolate', ['linear'], rank, 1, 5.5, 25, 4.2, 200, 3.4],
      },
    },
    {
      id: 'targets-selected',
      type: 'line',
      source: 'targets',
      filter: ['==', ['get', 'target_id'], ''],
      layout: { 'line-join': 'round' },
      paint: { 'line-color': COLORS.selected, 'line-width': 7 },
    },
    {
      id: 'targets-line-greenfield',
      type: 'line',
      source: 'targets',
      filter: ['!=', ['get', 'kind'], 'extension'],
      layout: { 'line-join': 'round' },
      paint: {
        'line-color': COLORS.greenfield,
        'line-width': ['interpolate', ['linear'], rank, 1, 3.2, 25, 2.2, 200, 1.5],
      },
    },
    {
      id: 'targets-line-extension',
      type: 'line',
      source: 'targets',
      filter: ['==', ['get', 'kind'], 'extension'],
      layout: { 'line-join': 'round' },
      paint: {
        'line-color': COLORS.extension,
        'line-width': ['interpolate', ['linear'], rank, 1, 3.2, 25, 2.2, 200, 1.5],
        'line-dasharray': [2.2, 1.4],
      },
    },
    // Public records drawn on top of the model output
    {
      id: 'geochem-circle',
      type: 'circle',
      source: 'geochem',
      paint: {
        'circle-color': ['case', ['==', ['get', 'qualifier'], '<'], COLORS.geochemBelow, COLORS.geochem],
        'circle-radius': geochemRadius([]),
        'circle-opacity': 0.85,
        'circle-stroke-color': '#10160a',
        'circle-stroke-width': 0.8,
      },
    },
    {
      id: 'drillholes-circle',
      type: 'circle',
      source: 'drillholes',
      paint: {
        'circle-color': COLORS.drillhole,
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 1.8, 14, 3.4],
        'circle-stroke-color': '#0b0f14',
        'circle-stroke-width': 0.8,
      },
    },
    {
      id: 'deposits-circle',
      type: 'circle',
      source: 'deposits',
      paint: {
        'circle-color': COLORS.deposit,
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 5, 3, 9, 4.5, 13, 6.5],
        'circle-stroke-color': COLORS.depositOutline,
        'circle-stroke-width': 1.6,
      },
    },
  ];
}

/** The user's uploaded data. Points are filled with the model's colour for their cell and ringed in orange. */
function userLayers(): AddLayerObject[] {
  return [
    {
      id: 'user-areas-fill',
      type: 'fill',
      source: 'user-areas',
      paint: { 'fill-color': USER_COLOR, 'fill-opacity': 0.1 },
    },
    {
      id: 'user-areas-casing',
      type: 'line',
      source: 'user-areas',
      layout: { 'line-join': 'round' },
      paint: { 'line-color': COLORS.casing, 'line-opacity': 0.7, 'line-width': 4.5 },
    },
    {
      id: 'user-areas-line',
      type: 'line',
      source: 'user-areas',
      layout: { 'line-join': 'round' },
      paint: { 'line-color': USER_COLOR, 'line-width': 2.2 },
    },
    {
      id: 'user-points-circle',
      type: 'circle',
      source: 'user-points',
      paint: {
        'circle-color': ['case', ['==', ['get', 'scored'], true], scoreColor(undefined), '#64707f'],
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 5, 3.2, 9, 5, 13, 7.5],
        'circle-stroke-color': USER_COLOR,
        'circle-stroke-width': ['interpolate', ['linear'], ['zoom'], 5, 1.2, 10, 2.2],
      },
    },
  ];
}

/** One line for the tooltip over a piece of the user's data. */
function describeUser(p: Record<string, unknown>): string {
  const name = typeof p.name === 'string' ? p.name : 'Your data';
  if (isNum(p.area_km2)) {
    const best = isNum(p.score_max) ? `best cell in the top ${Math.max(0.1, (1 - p.score_max) * 100).toFixed(1)}%` : 'not scored';
    return `Your area: ${name} — ${best}`;
  }
  if (!isNum(p.score)) return `Your data: ${name} — not on scored land`;
  return `Your data: ${name} — top ${Math.max(0.1, (1 - p.score) * 100).toFixed(1)}% of land (${String(p.band)})`;
}

const HEX = /^#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i;

/** Colour of a cell point by score, using the prospectivity legend when the API gives one. */
function scoreColor(legend: RasterLegend | undefined): ExpressionSpecification {
  const ok = legend && legend.colors.length >= 2 && legend.colors.every((c) => HEX.test(c)) && legend.max > legend.min;
  const colors = ok ? legend.colors : FALLBACK_SCORE_COLORS;
  const min = ok ? legend.min : 0;
  const max = ok ? legend.max : 1;
  const stops = colors.flatMap((c, i) => [min + ((max - min) * i) / (colors.length - 1), c]);
  return [
    'interpolate',
    ['linear'],
    ['coalesce', ['to-number', ['get', 'score']], min],
    ...stops,
  ] as unknown as ExpressionSpecification;
}

/** Circle size of a sample: small below detection, then steps at the given values. */
function geochemRadius(breaks: number[]): ExpressionSpecification {
  const sizes = [4.6, 6.4, 9];
  const detected: unknown =
    breaks.length === 0
      ? 3.4
      : ['step', ['coalesce', ['to-number', ['get', 'value_ppm']], 0], 3, ...breaks.flatMap((b, i) => [b, sizes[i]])];
  return ['case', ['==', ['get', 'qualifier'], '<'], 2.2, detected] as unknown as ExpressionSpecification;
}

/** Steps at the 50th, 90th and 98th percentile of the detected values on screen. */
function geochemBreaks(data: GeochemCollection | null): number[] {
  if (!data) return [];
  const values = data.features
    .filter((f) => f.properties.qualifier !== '<' && isNum(f.properties.value_ppm))
    .map((f) => f.properties.value_ppm as number)
    .sort((a, b) => a - b);
  if (values.length < 8) return [];
  const out: number[] = [];
  for (const q of [0.5, 0.9, 0.98]) {
    const v = values[Math.min(values.length - 1, Math.floor(q * values.length))]!;
    if (v > (out[out.length - 1] ?? values[0]!)) out.push(v);
  }
  return out;
}

function queryHits(map: MapLibreMap, point: { x: number; y: number }): MapHit[] {
  const layers = Object.values(HIT_LAYER).filter((id) => map.getLayer(id));
  if (!layers.length) return [];
  const pad = 4;
  const box: [PointLike, PointLike] = [
    [point.x - pad, point.y - pad],
    [point.x + pad, point.y + pad],
  ];
  const found = new Map<VectorLayerId, MapHit>();
  for (const f of map.queryRenderedFeatures(box, { layers })) {
    const layer = HIT_LAYER_TO_VECTOR[f.layer.id];
    if (layer && !found.has(layer)) found.set(layer, { layer, properties: { ...f.properties } });
  }
  return HIT_PRIORITY.flatMap((id) => {
    const hit = found.get(id);
    return hit ? [hit] : [];
  });
}

function rasterSourceId(layerId: string): string {
  return `model-${layerId}`;
}

function rasterOrder(id: string): number {
  const i = RASTER_DRAW_ORDER.indexOf(id);
  return i === -1 ? RASTER_DRAW_ORDER.length : i;
}

export function MapView(props: MapViewProps) {
  const {
    ref,
    basemap,
    extent,
    rasterLayers,
    rasterState,
    vectorOn,
    data,
    userPoints,
    userAreas,
    selectedTargetId,
    highlight,
    gotoPoint,
    children,
  } = props;

  const containerRef = useRef<HTMLDivElement>(null);
  const tooltipRef = useRef<HTMLDivElement>(null);
  const cursorRef = useRef<HTMLSpanElement>(null);
  const zoomRef = useRef<HTMLSpanElement>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const fittedRef = useRef(false);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);

  // Latest callbacks and flags, readable from map event handlers that are set up only once.
  const live = useRef(props);
  useEffect(() => {
    live.current = props;
  });

  /* ---------- Create the map once ---------- */
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const box = startBox();
    const start = box ? { bounds: box, fitBoundsOptions: { padding: 40 } } : { center: START_CENTER, zoom: START_ZOOM };
    let map: MapLibreMap;
    try {
      map = new MapLibreMap({
        container,
        style: baseStyle(),
        ...start,
        minZoom: 2,
        maxZoom: 19,
        attributionControl: false,
        dragRotate: false,
        pitchWithRotate: false,
        touchPitch: false,
        rollEnabled: false,
        maxPitch: 0,
      });
    } catch (err) {
      console.error(err);
      setFailed('The map could not start. This browser or device may not support WebGL.');
      return;
    }
    fittedRef.current = false;
    map.touchZoomRotate.disableRotation();
    map.keyboard.disableRotation();
    map.addControl(new NavigationControl({ showCompass: false }), 'top-right');
    map.addControl(new ScaleControl({ unit: 'metric', maxWidth: 140 }), 'bottom-left');
    map.addControl(new AttributionControl({ compact: true }), 'bottom-right');

    let viewTimer = 0;
    const emitView = () => {
      const b = map.getBounds();
      live.current.onViewChange({
        bbox: clampBBox([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]),
        zoom: map.getZoom(),
      });
    };
    const showZoom = () => {
      if (zoomRef.current) zoomRef.current.textContent = map.getZoom().toFixed(1);
    };

    map.on('load', () => {
      for (const id of VECTOR_DRAW_ORDER) map.addSource(id, { type: 'geojson', data: EMPTY });
      for (const layer of vectorLayers()) map.addLayer(layer);
      for (const id of ['user-areas', 'user-points']) map.addSource(id, { type: 'geojson', data: EMPTY });
      for (const layer of userLayers()) map.addLayer(layer);
      mapRef.current = map;
      setReady(true);
      showZoom();
      emitView();
    });

    map.on('moveend', () => {
      window.clearTimeout(viewTimer);
      viewTimer = window.setTimeout(emitView, 300);
    });
    map.on('zoom', showZoom);

    map.on('error', (e) => {
      const sourceId = (e as { sourceId?: unknown }).sourceId;
      if (typeof sourceId === 'string' && sourceId.startsWith('model-')) {
        live.current.onRasterError(sourceId.slice('model-'.length));
      }
      console.warn('Map error:', e.error?.message ?? e);
    });

    let frame = 0;
    let lastPoint: { x: number; y: number } | null = null;
    const hover = () => {
      frame = 0;
      const tip = tooltipRef.current;
      if (!lastPoint || !tip || !mapRef.current) return;
      const hits = queryHits(map, lastPoint);
      const top = hits[0];
      const front = hits.find((h) => !BACKGROUND_LAYERS.includes(h.layer));
      const own = map.queryRenderedFeatures(
        [
          [lastPoint.x - 4, lastPoint.y - 4],
          [lastPoint.x + 4, lastPoint.y + 4],
        ],
        { layers: USER_LAYERS },
      )[0];
      map.getCanvas().style.cursor = front || own ? 'pointer' : live.current.cellPick ? 'crosshair' : '';
      if (!top && !own) {
        tip.hidden = true;
        return;
      }
      // The user's own data sits on top, so it names itself first unless a record is right under the pointer.
      const showOwn = own && (!front || own.layer.id === 'user-points-circle');
      tip.textContent = showOwn ? describeUser(own.properties ?? {}) : describeHit(top!);
      tip.dataset.layer = showOwn ? 'user' : top!.layer;
      tip.hidden = false;
      const flip = lastPoint.x > container.clientWidth - 280;
      tip.style.transform = `translate(${lastPoint.x + (flip ? -14 : 14)}px, ${lastPoint.y + 14}px)${
        flip ? ' translateX(-100%)' : ''
      }`;
    };

    map.on('mousemove', (e) => {
      const ll = e.lngLat.wrap();
      if (cursorRef.current) cursorRef.current.textContent = fmtLatLon(ll.lat, ll.lng);
      lastPoint = { x: e.point.x, y: e.point.y };
      if (!frame) frame = window.requestAnimationFrame(hover);
    });
    map.on('mouseout', () => {
      lastPoint = null;
      if (cursorRef.current) cursorRef.current.textContent = '\u2014';
      if (tooltipRef.current) tooltipRef.current.hidden = true;
    });

    map.on('click', (e) => {
      const ll = e.lngLat.wrap();
      live.current.onClick({ lon: ll.lng, lat: ll.lat, hits: queryHits(map, e.point) });
    });

    return () => {
      window.clearTimeout(viewTimer);
      if (frame) window.cancelAnimationFrame(frame);
      mapRef.current = null;
      setReady(false);
      map.remove();
    };
  }, []);

  useImperativeHandle(
    ref,
    () => ({
      flyTo(lon, lat, minZoom = 12) {
        const map = mapRef.current;
        if (map) map.flyTo({ center: [lon, lat], zoom: Math.max(map.getZoom(), minZoom), speed: 1.6, curve: 1.3 });
      },
      fitBBox(bbox, maxZoom = 13) {
        mapRef.current?.fitBounds(
          [
            [bbox[0], bbox[1]],
            [bbox[2], bbox[3]],
          ],
          { padding: 80, maxZoom, speed: 1.6, curve: 1.3 },
        );
      },
    }),
    [],
  );

  /* ---------- Fit to the model extent, once ---------- */
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map || !extent || fittedRef.current || startBox()) return;
    fittedRef.current = true;
    map.fitBounds(
      [
        [extent[0], extent[1]],
        [extent[2], extent[3]],
      ],
      { padding: 40, duration: 0 },
    );
  }, [ready, extent]);

  /* ---------- Base map ---------- */
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const dark = basemap === 'dark';
    map.setLayoutProperty('base-satellite', 'visibility', basemap === 'satellite' ? 'visible' : 'none');
    map.setLayoutProperty('base-osm', 'visibility', basemap === 'satellite' ? 'none' : 'visible');
    // The dark map is the light map with its brightness turned over and most colour removed.
    map.setPaintProperty('base-osm', 'raster-brightness-min', dark ? 0.9 : 0);
    map.setPaintProperty('base-osm', 'raster-brightness-max', dark ? 0.08 : 1);
    map.setPaintProperty('base-osm', 'raster-saturation', dark ? -0.85 : -0.15);
  }, [ready, basemap]);

  /* ---------- Model maps (image overlays). An image is only fetched the first time it is shown. ---------- */
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const wanted = [...rasterLayers].sort((a, b) => rasterOrder(a.id) - rasterOrder(b.id));
    const wantedIds = new Set(wanted.map((l) => rasterSourceId(l.id)));
    for (const layer of map.getStyle().layers) {
      if (layer.id.startsWith('model-') && !wantedIds.has(layer.id)) {
        map.removeLayer(layer.id);
        map.removeSource(layer.id);
      }
    }
    wanted.forEach((layer, i) => {
      const id = rasterSourceId(layer.id);
      const state = rasterState[layer.id];
      const visible = state?.visible ?? false;
      if (!map.getSource(id)) {
        if (!visible) return;
        const above = wanted.slice(i + 1).find((l) => map.getLayer(rasterSourceId(l.id)));
        map.addSource(id, { type: 'image', url: layer.image ?? api.layerImageUrl(layer.id), coordinates: layer.bounds });
        map.addLayer(
          {
            id,
            type: 'raster',
            source: id,
            paint: {
              'raster-fade-duration': 0,
              // Start see-through and fade in, and fade when the opacity slider or the switch changes.
              'raster-opacity': 0,
              'raster-opacity-transition': { duration: 260, delay: 0 },
              // Smooth when zoomed out, sharp cell edges when zoomed in.
              'raster-resampling': ['step', ['zoom'], 'linear', 10, 'nearest'],
            },
          },
          above ? rasterSourceId(above.id) : FIRST_VECTOR_LAYER,
        );
      }
      // Hidden layers stay in the style at zero opacity, so switching one on or off is a fade, not a jump.
      map.setLayoutProperty(id, 'visibility', 'visible');
      map.setPaintProperty(id, 'raster-opacity', visible ? (state?.opacity ?? 1) : 0);
    });
  }, [ready, rasterLayers, rasterState]);

  /* ---------- Vector layers: visibility ---------- */
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    for (const id of VECTOR_DRAW_ORDER) {
      for (const layerId of MAP_LAYER_IDS[id]) {
        map.setLayoutProperty(layerId, 'visibility', vectorOn[id] ? 'visible' : 'none');
      }
    }
  }, [ready, vectorOn]);

  /* ---------- Vector layers: data ---------- */
  useSourceData(ready, mapRef, 'targets', data.targets);
  useSourceData(ready, mapRef, 'deposits', data.deposits);
  useSourceData(ready, mapRef, 'cells', data.cells);
  useSourceData(ready, mapRef, 'geochem', data.geochem);
  useSourceData(ready, mapRef, 'drillholes', data.drillholes);
  useSourceData(ready, mapRef, 'units', data.units);
  useSourceData(ready, mapRef, 'faults', data.faults);
  useSourceData(ready, mapRef, 'tenements', data.tenements);
  useSourceData(ready, mapRef, 'user-points', userPoints);
  useSourceData(ready, mapRef, 'user-areas', userAreas);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    map.setPaintProperty('geochem-circle', 'circle-radius', geochemRadius(geochemBreaks(data.geochem)));
  }, [ready, data.geochem]);

  const prospectivityLegend = rasterLayers.find((l) => l.id === PROSPECTIVITY_ID)?.legend;
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    map.setPaintProperty('cells-circle', 'circle-color', scoreColor(prospectivityLegend));
    map.setPaintProperty('user-points-circle', 'circle-color', [
      'case',
      ['==', ['get', 'scored'], true],
      scoreColor(prospectivityLegend),
      '#64707f',
    ]);
  }, [ready, prospectivityLegend]);

  /* ---------- Selected target outline ---------- */
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    map.setFilter('targets-selected', ['==', ['get', 'target_id'], selectedTargetId ?? '']);
  }, [ready, selectedTargetId]);

  /* ---------- Markers ---------- */
  const highlightLon = highlight?.lon;
  const highlightLat = highlight?.lat;
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map || highlightLon === undefined || highlightLat === undefined) return;
    const el = document.createElement('div');
    el.className = 'marker-highlight';
    const marker = new Marker({ element: el }).setLngLat([highlightLon, highlightLat]).addTo(map);
    return () => {
      marker.remove();
    };
  }, [ready, highlightLon, highlightLat]);

  const gotoLon = gotoPoint?.lon;
  const gotoLat = gotoPoint?.lat;
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map || gotoLon === undefined || gotoLat === undefined) return;
    const el = document.createElement('div');
    el.className = 'marker-goto';
    el.title = `Entered point: ${fmtLatLon(gotoLat, gotoLon)}`;
    const marker = new Marker({ element: el, anchor: 'bottom' }).setLngLat([gotoLon, gotoLat]).addTo(map);
    return () => {
      marker.remove();
    };
  }, [ready, gotoLon, gotoLat]);

  // Rank badges on the best targets. They are real buttons, so they can be reached with the Tab key.
  const targets = data.targets;
  const targetsOn = vectorOn.targets;
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map || !targets || !targetsOn) return;
    const best = [...targets.features]
      .filter((f) => isNum(f.properties.lon) && isNum(f.properties.lat))
      .sort((a, b) => a.properties.rank - b.properties.rank)
      .slice(0, MAX_BADGES);
    const markers = best.map((f) => {
      const p = f.properties;
      const el = document.createElement('button');
      el.type = 'button';
      el.className = `marker-rank marker-rank-${p.kind === 'extension' ? 'extension' : 'greenfield'}`;
      el.textContent = String(p.rank);
      el.setAttribute('aria-label', `${targetWord()} ${p.target_id}, rank ${p.rank}, ${p.kind}. Show details.`);
      el.addEventListener('click', (ev) => {
        ev.stopPropagation();
        live.current.onTargetBadge(p.target_id);
      });
      // Sit just above the best cell so the badge does not hide a small target.
      return new Marker({ element: el, anchor: 'bottom', offset: [0, -5] }).setLngLat([p.lon, p.lat]).addTo(map);
    });
    return () => {
      for (const m of markers) m.remove();
    };
  }, [ready, targets, targetsOn]);

  return (
    <div className="map-wrap">
      <div
        ref={containerRef}
        className="map"
        role="region"
        aria-label="Map. Everything on it can also be reached from the side panels."
      />
      <div ref={tooltipRef} className="map-tooltip" hidden />
      <div className="map-readout" aria-hidden="true">
        <span>
          Cursor (lat, lon) <span ref={cursorRef} className="num">{'\u2014'}</span>
        </span>
        <span>
          Zoom <span ref={zoomRef} className="num">{'\u2014'}</span>
        </span>
      </div>
      {failed && (
        <div className="map-failed" role="alert">
          {failed}
        </div>
      )}
      {children}
    </div>
  );
}

function useSourceData(
  ready: boolean,
  mapRef: { current: MapLibreMap | null },
  sourceId: VectorLayerId | 'user-points' | 'user-areas',
  collection: FeatureCollection | null,
) {
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const source = map.getSource<GeoJSONSource>(sourceId);
    if (source) void source.setData(collection ?? EMPTY);
  }, [ready, mapRef, sourceId, collection]);
}
