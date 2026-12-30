/**
 * Types for every response of the Earthmine HTTP API.
 * All coordinates are WGS84 degrees. A bbox is always [west, south, east, north].
 */
import type {
  Feature,
  FeatureCollection,
  Geometry,
  LineString,
  MultiLineString,
  MultiPolygon,
  Point,
  Polygon,
} from 'geojson';

export type BBox = [west: number, south: number, east: number, north: number];
export type LonLat = [lon: number, lat: number];

/* ---------- GET /api/meta ---------- */

export interface MetaCounts {
  cells?: number;
  targets?: number;
  deposits?: number;
  [name: string]: number | undefined;
}

export interface MetaAvailable {
  predictions?: boolean;
  targets?: boolean;
  deposits?: boolean;
  [name: string]: boolean | undefined;
}

export interface Meta {
  name: string;
  disclaimer: string;
  /** Cell size in metres. */
  cell_m: number;
  /** CRS of the model grid, for example "EPSG:7851". */
  crs: string;
  model_version: string | null;
  bbox: BBox | null;
  counts: MetaCounts;
  available: MetaAvailable;
}

/* ---------- GET /api/regions ---------- */

export interface RegionArea {
  id: string;
  name: string;
  note: string | null;
  bbox: BBox;
  known_systems: number;
  cells: number;
  /** Share of known gold systems in the best 10% of land, 0 to 1, with its 95% range. */
  scores: { label: string; top_10: number; range: [number, number] }[];
}

export interface RegionInfo {
  id: string;
  name: string;
  /** What made the main score: the AI model, or a written geology rule. */
  method: 'model' | 'rule';
  method_name: string;
  /** Where the known gold sites come from. */
  register: string;
  note: string | null;
  areas: RegionArea[];
  /** Rock classes in its geology map. Empty = the app's own list. */
  rock_classes: string[];
  /** Start of the address of every API call for this country. */
  api: string;
}

/* ---------- GET /api/layers ---------- */

export interface RasterLegend {
  min: number;
  max: number;
  label: string;
  /** Hex colours from min to max. */
  colors: string[];
}

export interface RasterLayerInfo {
  /** "prospectivity" | "uncertainty" | "out_of_distribution" | "coverage" */
  id: string;
  title: string;
  description: string;
  /** Image corners in the order top-left, top-right, bottom-right, bottom-left. */
  bounds: [LonLat, LonLat, LonLat, LonLat];
  legend: RasterLegend;
  /** Address of the picture, with its version, so the browser may keep it. */
  image?: string;
}

export type LayersResponse = RasterLayerInfo[];

/* ---------- Evidence (cells and targets) ---------- */

export interface Evidence {
  feature: string;
  /** Plain-English name of the input. */
  label: string;
  group: string;
  value: number | null;
  /** SHAP contribution. Positive raises the score, negative lowers it. */
  contribution: number;
}

/* ---------- GET /api/cells and /api/cells/{cell_id} ---------- */

export interface CellProperties {
  cell_id: number;
  score: number;
  uncertainty: number | null;
  ood_share: number | null;
  coverage: number | null;
}

export type CellFeature = Feature<Point, CellProperties>;

export interface CellCollection extends FeatureCollection<Point, CellProperties> {
  truncated?: boolean;
}

export interface CellDetail extends CellProperties {
  lon: number;
  lat: number;
  /** The AI model's rank, where the main score comes from something else. */
  ai_score?: number | null;
  evidence: Evidence[];
}

/* ---------- GET /api/targets and /api/targets/{target_id} ---------- */

export type TargetKind = 'greenfield' | 'extension';
export type DataQuality = 'good' | 'fair' | 'poor';

export interface TargetProperties {
  /** For example "EM-T0001". */
  target_id: string;
  /** 1 = best. */
  rank: number;
  kind: TargetKind;
  score_max: number;
  score_mean: number;
  n_cells: number;
  area_km2: number;
  /** Position of the best cell. */
  lon: number;
  lat: number;
  bbox: BBox;
  /** Mean spread of the rank between model runs. */
  uncertainty: number | null;
  ood_share: number | null;
  coverage: number | null;
  data_quality: DataQuality | null;
  known_gold_inside: number;
  nearest_known_gold_km: number | null;
  drillholes_within_2km: number | null;
  tenements: string[];
  /** Strongest first, up to 6. */
  evidence: Evidence[];
  recommended_next_step: string;
  model_version: string;
}

export type TargetGeometry = Polygon | MultiPolygon;
export type TargetFeature = Feature<TargetGeometry, TargetProperties>;
export type TargetCollection = FeatureCollection<TargetGeometry, TargetProperties>;

/* ---------- GET /api/deposits ---------- */

export interface DepositProperties {
  site_code: string;
  name: string | null;
  site_type: string | null;
  site_subtype: string | null;
  /** "mine" | "confirmed_deposit" for deposits. */
  record_class: string | null;
  commodity: string | null;
}

export type DepositCollection = FeatureCollection<Point, DepositProperties>;

/* ---------- GET /api/geochem ---------- */

export interface GeochemProperties {
  sampleid: string | number | null;
  sampletype: string | null;
  value_ppm: number | null;
  /** "=" measured, "<" below the detection limit. */
  qualifier: string | null;
}

export type GeochemCollection = FeatureCollection<Point, GeochemProperties>;

/* ---------- GET /api/drillholes ---------- */

export interface DrillholeProperties {
  collarid: string | number;
  holetype: string | null;
  maxdepth: number | null;
}

export interface DrillholeCollection extends FeatureCollection<Point, DrillholeProperties> {
  truncated?: boolean;
}

/* ---------- GET /api/geology ---------- */

export interface GeologyUnitProperties {
  lith_class?: string | null;
  code?: string | null;
  unitname?: string | null;
  [name: string]: unknown;
}

export interface GeologyFaultProperties {
  /** "fault" | "major_fault" | "fold" */
  structure_class?: string | null;
  [name: string]: unknown;
}

export type GeologyUnitCollection = FeatureCollection<Polygon | MultiPolygon, GeologyUnitProperties>;
export type GeologyFaultCollection = FeatureCollection<LineString | MultiLineString, GeologyFaultProperties>;

/* ---------- GET /api/tenements ---------- */

export interface TenementProperties {
  tenement_id?: string | null;
  [name: string]: unknown;
}

export type TenementCollection = FeatureCollection<Geometry, TenementProperties>;

/* ---------- Errors ---------- */

/** Body the API sends with an error status, for example 503 when a file is missing. */
export interface ApiErrorBody {
  detail?: unknown;
  message?: string;
  error?: string;
}

/* ---------- Query parameters ---------- */

export interface CellsQuery {
  bbox?: BBox;
  min_score?: number;
  max_uncertainty?: number;
  limit?: number;
}

export interface TargetsQuery {
  bbox?: BBox;
  min_score?: number;
  max_uncertainty?: number;
  kind?: TargetKind;
}

export interface DepositsQuery {
  bbox?: BBox;
  record_class?: string;
  /** Gold only unless set to "all". */
  commodity?: 'all';
}

export interface GeochemQuery {
  bbox?: BBox;
  /** Element symbol in lower case, "au" by default. */
  element?: string;
}

export interface DrillholesQuery {
  bbox: BBox;
  limit?: number;
}

export type GeologyLayer = 'units' | 'faults';

export interface ExportLink {
  id: string;
  label: string;
  href: string;
  filename: string;
}

/* ---------- Your data: POST /api/analyse ---------- */

export type ScoreBand = 'very high' | 'high' | 'moderate' | 'low' | 'not scored';

export interface UploadPointProperties {
  name: string;
  /** False when the point is on land the model has not scored. */
  scored: boolean;
  cell_id: number | null;
  score: number | null;
  /** 2 means "in the best 2% of scored land". */
  top_percent: number | null;
  band: ScoreBand;
  uncertainty: number | null;
  coverage: number | null;
  outside_training_range: number | null;
  nearest_target?: string;
  nearest_target_km?: number | null;
  inside_target?: boolean;
  nearest_known_gold_km?: number | null;
  /** Number columns of the uploaded table are passed through under their own names. */
  [column: string]: unknown;
}

export interface UploadAreaProperties {
  name: string;
  area_km2: number;
  cells_scored: number;
  share_scored: number;
  score_mean: number | null;
  score_max: number | null;
  band: ScoreBand;
  top_1: number | null;
  top_5: number | null;
  top_10: number | null;
  top_20: number | null;
  targets: string[];
  known_gold_inside: number;
  best_lon: number | null;
  best_lat: number | null;
  best_cell_id: number | null;
}

export interface UploadColumn {
  column: string;
  n: number;
  median: number;
  max: number;
  n_on_scored_land: number;
  spearman: number | null;
  reading: string;
}

export interface UploadSummary {
  items: number;
  scored: number;
  not_scored: number | null;
  score_median: number | null;
  score_max: number | null;
  top_1: number | null;
  top_5: number | null;
  top_10: number | null;
  top_20: number | null;
  reading: string;
}

export type UploadPointFeature = Feature<Point, UploadPointProperties>;
export type UploadAreaFeature = Feature<Polygon | MultiPolygon, UploadAreaProperties>;

export interface Analysis {
  name: string;
  kind: 'points' | 'areas' | 'mixed';
  model_version: string | null;
  disclaimer: string;
  notes: string[];
  summary: UploadSummary;
  columns: UploadColumn[];
  points: FeatureCollection<Point, UploadPointProperties> | null;
  areas: FeatureCollection<Polygon | MultiPolygon, UploadAreaProperties> | null;
  best_cells: { name: string; lon: number; lat: number; score: number }[];
}
