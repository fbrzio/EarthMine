import { isModel } from '../region';
import { MAX_UNCERTAINTY } from '../map/config';
import type { Filters } from '../state';

interface FiltersPanelProps {
  filters: Filters;
  onChange: (next: Filters) => void;
  onReset: () => void;
  active: boolean;
}

const KINDS: { id: Filters['kind']; label: string }[] = [
  { id: 'both', label: 'Both' },
  { id: 'greenfield', label: 'Greenfield' },
  { id: 'extension', label: 'Extension' },
];

/** Filters for the targets and for the "cells passing the filters" layer. */
export function FiltersPanel({ filters, onChange, onReset, active }: FiltersPanelProps) {
  const noLimit = filters.maxUncertainty >= MAX_UNCERTAINTY;
  return (
    <section className="group" aria-labelledby="h-filters">
      <div className="group-head">
        <h2 id="h-filters">Filters</h2>
        <button type="button" className="link-btn" onClick={onReset} disabled={!active}>
          Reset
        </button>
      </div>
      <p className="layer-note">These apply to the {isModel() ? 'AI targets' : 'targets'} and to the cells layer.</p>

      <label className="field" htmlFor="f-min-score">
        <span className="field-label">Minimum prospectivity</span>
        <output className="num" htmlFor="f-min-score">
          {filters.minScore.toFixed(2)}
        </output>
      </label>
      <input
        id="f-min-score"
        className="range"
        type="range"
        min={0}
        max={1}
        step={0.01}
        value={filters.minScore}
        aria-valuetext={filters.minScore === 0 ? 'no minimum' : filters.minScore.toFixed(2)}
        onChange={(e) => onChange({ ...filters, minScore: Number(e.target.value) })}
      />
      <div className="range-ends" aria-hidden="true">
        <span>0 = show all</span>
        <span>1 = best land</span>
      </div>

      {isModel() && (
        <>
      <label className="field" htmlFor="f-max-unc">
        <span className="field-label">Maximum uncertainty</span>
        <output className="num" htmlFor="f-max-unc">
          {noLimit ? 'no limit' : filters.maxUncertainty.toFixed(2)}
        </output>
      </label>
      <input
        id="f-max-unc"
        className="range"
        type="range"
        min={0}
        max={MAX_UNCERTAINTY}
        step={0.01}
        value={filters.maxUncertainty}
        aria-valuetext={noLimit ? 'no limit' : filters.maxUncertainty.toFixed(2)}
        onChange={(e) => onChange({ ...filters, maxUncertainty: Number(e.target.value) })}
      />
      <div className="range-ends" aria-hidden="true">
        <span>0 = steadiest only</span>
        <span>0.5 = show all</span>
      </div>
        </>
      )}

      <div className="field">
        <span className="field-label" id="h-kind">
          Target kind
        </span>
      </div>
      <div className="segmented" role="radiogroup" aria-labelledby="h-kind">
        {KINDS.map((k) => (
          <label key={k.id} className={`segment ${filters.kind === k.id ? 'is-on' : ''}`}>
            <input
              type="radio"
              name="target-kind"
              value={k.id}
              checked={filters.kind === k.id}
              onChange={() => onChange({ ...filters, kind: k.id })}
            />
            <span>{k.label}</span>
          </label>
        ))}
      </div>
    </section>
  );
}
