import { useMemo, useState } from 'react';
import type { ApiError } from '../api/client';
import type { TargetFeature } from '../api/types';
import { fmt, isNum } from '../lib/format';
import { isModel, targetWord } from '../region';
import { KIND_LABEL } from '../map/config';
import type { TargetSortKey } from '../state';

interface TargetListProps {
  targets: TargetFeature[] | null;
  loading: boolean;
  error: ApiError | null;
  selectedId: string | null;
  filtersActive: boolean;
  onPick: (feature: TargetFeature) => void;
}

const COLUMNS: { key: TargetSortKey; label: string; full: string; numeric: boolean }[] = [
  { key: 'rank', label: '#', full: 'Rank', numeric: true },
  { key: 'target_id', label: 'Target', full: 'Target', numeric: false },
  { key: 'score_max', label: 'Score', full: 'Best score', numeric: true },
  { key: 'uncertainty', label: 'Unc.', full: 'Uncertainty', numeric: true },
  { key: 'area_km2', label: 'km\u00b2', full: 'Area in square kilometres', numeric: true },
];

/** The natural first click: best rank first, highest score first, lowest uncertainty first. */
const FIRST_DIRECTION: Record<TargetSortKey, 1 | -1> = {
  rank: 1,
  target_id: 1,
  score_max: -1,
  uncertainty: 1,
  area_km2: -1,
};

/** Sorts a copy. Missing values always go last. Ties fall back to rank. */
function sortTargets(list: TargetFeature[], key: TargetSortKey, direction: 1 | -1): TargetFeature[] {
  return [...list].sort((a, b) => {
    const byRank = a.properties.rank - b.properties.rank;
    if (key === 'target_id') return direction * a.properties.target_id.localeCompare(b.properties.target_id);
    const x = a.properties[key];
    const y = b.properties[key];
    if (!isNum(x) || !isNum(y)) return isNum(x) ? -1 : isNum(y) ? 1 : byRank;
    return direction * (x - y) || byRank;
  });
}

export function TargetList({ targets, loading, error, selectedId, filtersActive, onPick }: TargetListProps) {
  const [sortKey, setSortKey] = useState<TargetSortKey>('rank');
  const [direction, setDirection] = useState<1 | -1>(1);

  const sorted = useMemo(
    () => (targets ? sortTargets(targets, sortKey, direction) : []),
    [targets, sortKey, direction],
  );

  function sortBy(key: TargetSortKey) {
    if (key === sortKey) {
      setDirection((d) => (d === 1 ? -1 : 1));
    } else {
      setSortKey(key);
      setDirection(FIRST_DIRECTION[key]);
    }
  }

  if (error) {
    return (
      <p className={`notice ${error.kind === 'unavailable' ? '' : 'notice-error'}`} role="status">
        {error.kind === 'network'
          ? 'Targets could not be loaded: no answer from the API.'
          : `${error.kind === 'unavailable' ? 'Targets are not ready yet.' : 'Targets could not be loaded.'} ${error.message}`}
      </p>
    );
  }
  if (!targets) {
    return (
      <p className="muted" role="status">
        {loading ? 'Loading targets\u2026' : 'No targets loaded.'}
      </p>
    );
  }
  if (targets.length === 0) {
    return (
      <p className="notice" role="status">
        {filtersActive
          ? 'No targets match these filters. Lower the minimum prospectivity or raise the maximum uncertainty.'
          : 'There are no targets here.'}
      </p>
    );
  }

  return (
    <div className="target-table-wrap">
      <table className="target-table">
        <caption className="sr-only">{targetWord()}s. Choose a column heading to sort. Choose a target to fly to it.</caption>
        <thead>
          <tr>
            {COLUMNS.filter((c) => c.key !== 'uncertainty' || isModel()).map((col) => {
              const active = col.key === sortKey;
              return (
                <th
                  key={col.key}
                  scope="col"
                  className={col.numeric ? 'numeric' : undefined}
                  aria-sort={active ? (direction === 1 ? 'ascending' : 'descending') : 'none'}
                >
                  <button type="button" className="th-btn" onClick={() => sortBy(col.key)} title={`Sort by ${col.full}`}>
                    <span aria-hidden="true">{col.label}</span>
                    <span className="sr-only">{col.full}</span>
                    <span className="sort-mark" aria-hidden="true">
                      {active ? (direction === 1 ? '\u25b2' : '\u25bc') : ''}
                    </span>
                  </button>
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {sorted.map((f) => {
            const p = f.properties;
            const kind = p.kind === 'extension' ? 'extension' : 'greenfield';
            const selected = p.target_id === selectedId;
            return (
              <tr key={p.target_id} className={selected ? 'is-selected' : undefined} onClick={() => onPick(f)}>
                <td className="numeric num">{p.rank}</td>
                <td>
                  <button
                    type="button"
                    className="row-btn"
                    aria-current={selected ? 'true' : undefined}
                    onClick={(e) => {
                      e.stopPropagation();
                      onPick(f);
                    }}
                  >
                    <span className={`kind-dot kind-dot-${kind}`} aria-hidden="true" />
                    {p.target_id}
                    <span className="sr-only">, {KIND_LABEL[kind]}</span>
                  </button>
                </td>
                <td className="numeric num">{fmt(p.score_max, 3)}</td>
                {isModel() && <td className="numeric num">{fmt(p.uncertainty, 3)}</td>}
                <td className="numeric num">{fmt(p.area_km2, 1)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
