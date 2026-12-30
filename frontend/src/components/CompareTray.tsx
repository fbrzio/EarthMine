import { useState } from 'react';
import type { Evidence, TargetFeature, TargetProperties } from '../api/types';
import { asList, fmt, fmtInt, fmtShare, humanise, isNum } from '../lib/format';
import { KIND_LABEL, MAX_COMPARE } from '../map/config';

interface CompareTrayProps {
  targets: TargetFeature[];
  onPick: (feature: TargetFeature) => void;
  onRemove: (targetId: string) => void;
  onClear: () => void;
}

function strongest(p: TargetProperties): string {
  const first = asList<Evidence>(p.evidence)[0];
  if (!first) return '\u2014';
  const label = first.label || humanise(first.feature);
  return `${label} (${first.contribution >= 0 ? 'raises' : 'lowers'})`;
}

const ROWS: { label: string; value: (p: TargetProperties) => string; numeric?: boolean }[] = [
  { label: 'Rank', value: (p) => fmtInt(p.rank), numeric: true },
  { label: 'Kind', value: (p) => KIND_LABEL[p.kind === 'extension' ? 'extension' : 'greenfield'] },
  { label: 'Best score', value: (p) => fmt(p.score_max, 3), numeric: true },
  { label: 'Mean score', value: (p) => fmt(p.score_mean, 3), numeric: true },
  { label: 'Uncertainty', value: (p) => fmt(p.uncertainty, 3), numeric: true },
  { label: 'Data quality', value: (p) => humanise(p.data_quality) },
  { label: 'Area (km\u00b2)', value: (p) => fmt(p.area_km2, 2), numeric: true },
  { label: 'Known gold inside', value: (p) => fmtInt(p.known_gold_inside), numeric: true },
  {
    label: 'Nearest known gold (km)',
    value: (p) => (isNum(p.nearest_known_gold_km) ? fmt(p.nearest_known_gold_km, 1) : '\u2014'),
    numeric: true,
  },
  { label: 'Drillholes within 2 km', value: (p) => fmtInt(p.drillholes_within_2km), numeric: true },
  { label: 'Data coverage', value: (p) => fmtShare(p.coverage), numeric: true },
  { label: 'Inputs outside training range', value: (p) => fmtShare(p.ood_share), numeric: true },
  {
    label: 'Tenements',
    value: (p) => {
      const t = asList<string>(p.tenements);
      return t.length ? t.join(', ') : 'None listed';
    },
  },
  { label: 'Strongest evidence', value: strongest },
  { label: 'Recommended next step', value: (p) => p.recommended_next_step || '\u2014' },
];

/** Up to four targets side by side. */
export function CompareTray({ targets, onPick, onRemove, onClear }: CompareTrayProps) {
  const [open, setOpen] = useState(true);
  if (targets.length === 0) return null;

  return (
    <section className="compare" aria-label="Compare targets">
      <div className="compare-head">
        <button type="button" className="compare-toggle" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
          <span aria-hidden="true">{open ? '\u25be' : '\u25b8'}</span> Compare targets
          <span className="muted">
            {' '}
            ({targets.length} of {MAX_COMPARE})
          </span>
        </button>
        <button type="button" className="link-btn" onClick={onClear}>
          Clear all
        </button>
      </div>
      {open && (
        <div className="compare-scroll">
          <table className="compare-table">
            <thead>
              <tr>
                <th scope="col">
                  <span className="sr-only">Measure</span>
                </th>
                {targets.map((f) => {
                  const p = f.properties;
                  const kind = p.kind === 'extension' ? 'extension' : 'greenfield';
                  return (
                    <th scope="col" key={p.target_id}>
                      <div className="compare-col">
                        <button type="button" className="row-btn" onClick={() => onPick(f)} title="Show on the map">
                          <span className={`kind-dot kind-dot-${kind}`} aria-hidden="true" />
                          {p.target_id}
                        </button>
                        <button
                          type="button"
                          className="icon-btn"
                          onClick={() => onRemove(p.target_id)}
                          aria-label={`Remove ${p.target_id} from compare`}
                        >
                          <span aria-hidden="true">&times;</span>
                        </button>
                      </div>
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {ROWS.map((row) => (
                <tr key={row.label}>
                  <th scope="row">{row.label}</th>
                  {targets.map((f) => (
                    <td key={f.properties.target_id} className={row.numeric ? 'num' : undefined}>
                      {row.value(f.properties)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
