import { fmt, fmtValue, humanise, isNum } from '../lib/format';
import { isModel, outputWord, targetWord } from '../region';
import { LITH_LABEL, STRUCTURE_LABEL, type VectorLayerId } from './config';

/** Something under the pointer. Properties are flat: lists arrive as JSON text from the map. */
export interface MapHit {
  layer: VectorLayerId;
  properties: Record<string, unknown>;
}

function text(v: unknown): string | null {
  if (v === null || v === undefined) return null;
  const s = String(v).trim();
  return s ? s : null;
}

export function lithLabel(lithClass: unknown): string {
  const id = text(lithClass);
  return id ? (LITH_LABEL[id] ?? humanise(id)) : 'Rock unit';
}

export function structureLabel(structureClass: unknown): string {
  const id = text(structureClass);
  return id ? (STRUCTURE_LABEL[id] ?? humanise(id)) : 'Structure';
}

/** A 500 m square of land with a score. */
export function cellWord(): string {
  return `${isModel() ? 'Model cell' : 'Land cell'} (${outputWord()})`;
}

/** What kind of thing a hit is. Known gold and AI targets are always named apart. */
export function hitKindLabel(layer: VectorLayerId): string {
  switch (layer) {
    case 'targets':
      return `${targetWord()} (${outputWord()})`;
    case 'deposits':
      return 'Known gold (public record)';
    case 'cells':
      return cellWord();
    case 'geochem':
      return 'Geochemistry sample (public record)';
    case 'drillholes':
      return 'Drillhole (public record)';
    case 'units':
      return 'Rock unit (geology map)';
    case 'faults':
      return 'Structure (geology map)';
    case 'tenements':
      return 'Mining tenement';
  }
}

/** Short name of the hit itself. */
export function hitName(hit: MapHit): string {
  const p = hit.properties;
  switch (hit.layer) {
    case 'targets': {
      const rank = isNum(p.rank) ? `, rank ${p.rank}` : '';
      return `${text(p.target_id) ?? 'Target'}${rank}`;
    }
    case 'deposits':
      return text(p.name) ?? text(p.site_code) ?? 'Unnamed site';
    case 'cells':
      return `Cell ${text(p.cell_id) ?? ''}, score ${fmt(isNum(p.score) ? p.score : null, 3)}`;
    case 'geochem':
      if (p.qualifier === '<') return 'Below the detection limit';
      return isNum(p.value_ppm) ? `${fmtValue(p.value_ppm)} ppm` : 'No value';
    case 'drillholes': {
      const type = text(p.holetype);
      return `${text(p.collarid) ?? 'Collar'}${type ? `, ${type}` : ''}`;
    }
    case 'units': {
      const name = text(p.unitname);
      return name ? `${lithLabel(p.lith_class)}: ${name}` : lithLabel(p.lith_class);
    }
    case 'faults':
      return structureLabel(p.structure_class);
    case 'tenements':
      return text(p.tenement_id) ?? 'Tenement';
  }
}

export function describeHit(hit: MapHit): string {
  return `${hitKindLabel(hit.layer)}: ${hitName(hit)}`;
}
