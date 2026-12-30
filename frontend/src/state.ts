/** Shapes shared by the app's components. */
import type { Analysis, CellDetail, CellProperties, TargetFeature, TargetKind } from './api/types';
import type { MapHit } from './map/describe';

export interface Filters {
  /** Lowest prospectivity score to show, 0 to 1. */
  minScore: number;
  /** Highest uncertainty to show, 0 to 0.5. */
  maxUncertainty: number;
  kind: 'both' | TargetKind;
}

export interface LonLatPoint {
  lon: number;
  lat: number;
}

export interface TargetSelection {
  type: 'target';
  feature: TargetFeature;
  /** Where the map was clicked, if the target was picked on the map. */
  click: LonLatPoint | null;
  also: MapHit[];
}

export interface CellSelection extends LonLatPoint {
  type: 'cell';
  status: 'loading' | 'ready' | 'none' | 'error';
  /** Score and checks from the cell list. */
  summary: CellProperties | null;
  /** Full answer with evidence, when it could be loaded. */
  detail: CellDetail | null;
  message: string | null;
  also: MapHit[];
}

/** A public record or map feature: deposit, sample, drillhole, rock unit, structure or tenement. */
export interface RecordSelection extends LonLatPoint {
  type: 'record';
  hit: MapHit;
  also: MapHit[];
}

export type Selection = TargetSelection | CellSelection | RecordSelection;

export type StatusTone = 'muted' | 'warn' | 'error';

export interface LayerStatus {
  tone: StatusTone;
  text: string;
}

export type TargetSortKey = 'rank' | 'target_id' | 'score_max' | 'uncertainty' | 'area_km2';

/** One uploaded file and what the model says about it. Kept in the browser only. */
export interface Upload {
  id: number;
  analysis: Analysis;
  /** Drawn on the map. */
  visible: boolean;
}
