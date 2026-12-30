/** Map settings in one place: base maps, colours, layer names and zoom limits. */
import { isHome, isModel, ranksPerArea, region, targetWord } from '../region';

export type BasemapId = 'satellite' | 'light' | 'dark';

export const BASEMAPS: { id: BasemapId; label: string }[] = [
  { id: 'satellite', label: 'Satellite' },
  { id: 'light', label: 'Map, light' },
  { id: 'dark', label: 'Map, dark' },
];

/** Esri World Imagery. The attribution is the service's own copyright text. */
export const SATELLITE_TILES =
  'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
export const SATELLITE_ATTRIBUTION = 'Source: Esri, Vantor, Earthstar Geographics, and the GIS User Community';

/** OpenStreetMap standard tiles. The dark map is the same tiles with the brightness turned over. */
export const OSM_TILES = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
export const OSM_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors';

/** Shown until /api/meta gives the real extent: Eastern Goldfields, Western Australia. */
export const START_CENTER: [number, number] = [121.5, -30.5];
export const START_ZOOM = 5.5;

export const COLORS = {
  greenfield: '#29d3e6',
  extension: '#f062d8',
  deposit: '#f2c230',
  depositOutline: '#1b1300',
  geochem: '#a3e635',
  geochemBelow: '#94a3b8',
  drillhole: '#e2e8f0',
  fault: '#ff8a65',
  fold: '#ffd0a8',
  tenement: '#ffffff',
  casing: '#0b0f14',
  selected: '#ffffff',
} as const;

export const KIND_LABEL = {
  greenfield: 'Greenfield',
  extension: 'Extension',
} as const;

export const KIND_HELP = {
  greenfield: 'Away from recorded gold',
  extension: 'Next to recorded gold',
} as const;

/* ---------- Vector layers ---------- */

export type VectorLayerId =
  | 'targets'
  | 'deposits'
  | 'cells'
  | 'geochem'
  | 'drillholes'
  | 'units'
  | 'faults'
  | 'tenements';

export interface VectorLayerDef {
  id: VectorLayerId;
  title: string;
  note: string;
  /** Data is only asked for at this zoom or closer. */
  minZoom: number;
  defaultOn: boolean;
}

export const VECTOR_LAYERS: VectorLayerDef[] = [
  {
    id: 'targets',
    title: 'AI target (model output)',
    note: 'Areas the model ranks highest. Cyan = greenfield, magenta dashed = extension.',
    minZoom: 0,
    defaultOn: true,
  },
  {
    id: 'deposits',
    title: 'Known gold (public record)',
    note: 'Recorded gold mines and deposits from the state register.',
    minZoom: 0,
    defaultOn: true,
  },
  {
    id: 'cells',
    title: 'Cells passing the filters',
    note: '500 m model cells in view that meet the filters, best first.',
    minZoom: 0,
    defaultOn: false,
  },
  {
    id: 'geochem',
    title: 'Geochemistry samples',
    note: 'Government surface samples. Bigger circle = higher value among the samples on screen.',
    minZoom: 8,
    defaultOn: false,
  },
  {
    id: 'drillholes',
    title: 'Drillholes',
    note: 'Drillhole collars from the public record.',
    minZoom: 10,
    defaultOn: false,
  },
  {
    id: 'units',
    title: 'Geology: rock units',
    note: 'Bedrock map units, coloured by rock class.',
    minZoom: 8,
    defaultOn: false,
  },
  {
    id: 'faults',
    title: 'Geology: faults and folds',
    note: 'Mapped structures. Thick line = major fault.',
    minZoom: 8,
    defaultOn: false,
  },
  {
    id: 'tenements',
    title: 'Mining tenements',
    note: 'Tenement outlines, if they have been loaded.',
    minZoom: 9,
    defaultOn: false,
  },
];

/** Title and note of a layer in the words of the country on screen. */
export function layerText(def: VectorLayerDef): { title: string; note: string } {
  if (isHome()) return def;
  const r = region();
  if (def.id === 'targets') {
    return {
      title: isModel() ? def.title : `${targetWord()} (${r.method_name})`,
      note: `Best 2% of land${ranksPerArea() ? ' in each area' : ''} by the ${r.method_name}. Cyan = greenfield, magenta dashed = extension.`,
    };
  }
  if (def.id === 'deposits') return { title: def.title, note: `Recorded gold mines, deposits and occurrences. Source: ${r.register}.` };
  if (def.id === 'cells') return { title: def.title, note: '500 m cells in view that meet the filters, best first.' };
  return def;
}

/** Layers that need a file the server may not have. Missing ones are left out of the list for other countries. */
export const LAYER_FILE: Partial<Record<VectorLayerId, string>> = {
  geochem: 'geochem',
  drillholes: 'drillholes',
  units: 'geology_units',
  faults: 'geology_faults',
  tenements: 'tenements',
};

export const VECTOR_LAYER_BY_ID = Object.fromEntries(VECTOR_LAYERS.map((l) => [l.id, l])) as Record<
  VectorLayerId,
  VectorLayerDef
>;

/** MapLibre layer ids drawn for each vector layer, bottom first. */
export const MAP_LAYER_IDS: Record<VectorLayerId, string[]> = {
  units: ['units-fill', 'units-line'],
  tenements: ['tenements-fill', 'tenements-line'],
  faults: ['faults-line'],
  cells: ['cells-circle'],
  targets: [
    'targets-fill',
    'targets-casing',
    'targets-selected',
    'targets-line-greenfield',
    'targets-line-extension',
  ],
  geochem: ['geochem-circle'],
  drillholes: ['drillholes-circle'],
  deposits: ['deposits-circle'],
};

/** Draw order of the vector layers, bottom first. */
export const VECTOR_DRAW_ORDER: VectorLayerId[] = [
  'units',
  'tenements',
  'faults',
  'cells',
  'targets',
  'geochem',
  'drillholes',
  'deposits',
];

/** The MapLibre layer of each vector layer that answers clicks and hovers. */
export const HIT_LAYER: Record<VectorLayerId, string> = {
  deposits: 'deposits-circle',
  geochem: 'geochem-circle',
  drillholes: 'drillholes-circle',
  targets: 'targets-fill',
  cells: 'cells-circle',
  faults: 'faults-line',
  tenements: 'tenements-fill',
  units: 'units-fill',
};

/** When several things sit under the pointer, the first in this list wins. */
export const HIT_PRIORITY: VectorLayerId[] = [
  'deposits',
  'geochem',
  'drillholes',
  'targets',
  'cells',
  'faults',
  'tenements',
  'units',
];

/** Area layers that cover the whole map. They never block a click on a model cell. */
export const BACKGROUND_LAYERS: VectorLayerId[] = ['tenements', 'units'];

/* ---------- Raster overlays ---------- */

/** Draw order of the model maps, bottom first. Unknown ids go on top. */
export const RASTER_DRAW_ORDER = ['coverage', 'out_of_distribution', 'uncertainty', 'prospectivity', 'ai_model'];
export const RASTER_DEFAULT_ON = ['prospectivity'];
export const RASTER_DEFAULT_OPACITY = 0.7;
export const PROSPECTIVITY_ID = 'prospectivity';
/** Maps that rank the land. Only one of them is shown at a time. */
export const RANKING_IDS = [PROSPECTIVITY_ID, 'ai_model'];

/** Used for the cell points when the API gives no prospectivity legend. */
export const FALLBACK_SCORE_COLORS = ['#440154', '#3b528b', '#21918c', '#5ec962', '#fde725'];

/* ---------- Geology ---------- */

/** Rock classes written by earthmine.preprocessing.geology.lithology_class. */
export const LITH_CLASSES: { id: string; label: string; color: string }[] = [
  { id: 'mafic_volcanic', label: 'Mafic volcanic rock', color: '#3f9b55' },
  { id: 'mafic_intrusive', label: 'Mafic intrusive rock', color: '#1f7a7a' },
  { id: 'ultramafic', label: 'Ultramafic rock', color: '#9461c2' },
  { id: 'felsic_volcanic', label: 'Felsic volcanic rock', color: '#d9a05b' },
  { id: 'sedimentary', label: 'Sedimentary rock', color: '#8fb7d9' },
  { id: 'bif_chert', label: 'Banded iron formation or chert', color: '#b0413e' },
  { id: 'granite', label: 'Granite', color: '#e58fa0' },
  { id: 'gneiss', label: 'Gneiss', color: '#c9a0c0' },
  { id: 'syenite', label: 'Syenite', color: '#d95f7f' },
  { id: 'late_basin', label: 'Late basin sediments', color: '#5f7fbf' },
  { id: 'dyke_proterozoic', label: 'Proterozoic dyke', color: '#5a5a5a' },
  { id: 'cover_other', label: 'Cover or other', color: '#9a9a8a' },
];
/** Broader classes, used by geology maps that do not split rocks as finely. */
const LITH_CLASSES_BROAD: typeof LITH_CLASSES = [
  { id: 'plutonic', label: 'Intrusive rock (pluton)', color: '#e58fa0' },
  { id: 'subvolcanic', label: 'Shallow intrusive rock', color: '#d95f7f' },
  { id: 'volcanic', label: 'Volcanic rock', color: '#3f9b55' },
  { id: 'volcanosedimentary', label: 'Mixed volcanic and sedimentary rock', color: '#d9a05b' },
  { id: 'metamorphic', label: 'Metamorphic rock', color: '#c9a0c0' },
  { id: 'carbonate', label: 'Limestone, dolomite or marble', color: '#5f7fbf' },
  { id: 'dyke_vein', label: 'Dyke or vein', color: '#b0413e' },
];
export const ALL_LITH_CLASSES = [...LITH_CLASSES, ...LITH_CLASSES_BROAD];

/** The classes the legend lists for the country on screen. */
export function lithClasses(): typeof LITH_CLASSES {
  const ids = region().rock_classes;
  return ids.length ? ALL_LITH_CLASSES.filter((c) => ids.includes(c.id)) : LITH_CLASSES;
}
export const LITH_OTHER_COLOR = '#7c8794';
export const LITH_LABEL = Object.fromEntries(ALL_LITH_CLASSES.map((c) => [c.id, c.label])) as Record<string, string>;

export const STRUCTURE_LABEL: Record<string, string> = {
  major_fault: 'Major fault',
  fault: 'Fault',
  fold: 'Fold',
};

/* ---------- Geochemistry ---------- */

/** Elements kept in the processed surface geochemistry table (PATHFINDERS in build_tables.py). */
export const GEOCHEM_ELEMENTS: { id: string; label: string }[] = [
  { id: 'au', label: 'Gold (Au)' },
  { id: 'as', label: 'Arsenic (As)' },
  { id: 'sb', label: 'Antimony (Sb)' },
  { id: 'ag', label: 'Silver (Ag)' },
  { id: 'cu', label: 'Copper (Cu)' },
  { id: 'w', label: 'Tungsten (W)' },
  { id: 'bi', label: 'Bismuth (Bi)' },
  { id: 'te', label: 'Tellurium (Te)' },
  { id: 'hg', label: 'Mercury (Hg)' },
  { id: 's', label: 'Sulfur (S)' },
  { id: 'pb', label: 'Lead (Pb)' },
  { id: 'zn', label: 'Zinc (Zn)' },
];

/* ---------- Filters ---------- */

export const MAX_UNCERTAINTY = 0.5;
export const MAX_COMPARE = 4;
/** How many target rank badges to draw on the map. */
export const MAX_BADGES = 30;
