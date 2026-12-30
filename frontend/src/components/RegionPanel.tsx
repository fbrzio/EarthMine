import type { BBox, RegionArea } from '../api/types';
import { isNum } from '../lib/format';
import { region } from '../region';

const pct = (v: number) => `${Math.round(v * 100)}%`;

function AreaCard({ area, onZoom }: { area: RegionArea; onZoom: (bbox: BBox) => void }) {
  return (
    <li className="area-card">
      <div className="area-head">
        <strong>{area.name}</strong>
        <button type="button" className="link-btn" onClick={() => onZoom(area.bbox)} aria-label={`Show ${area.name} on the map`}>
          Show
        </button>
      </div>
      {area.note && <p className="area-note">{area.note}</p>}
      <dl className="area-scores">
        {area.scores.map((s) => (
          <div key={s.label}>
            <dt>{s.label}</dt>
            <dd>
              <span className="area-bar" aria-hidden="true">
                <i style={{ width: pct(s.top_10) }} />
                <b />
              </span>
              <span className="num">
                {pct(s.top_10)}
                {s.range.every(isNum) && <span className="muted"> ({s.range.map((v) => Math.round(v * 100)).join('\u2013')})</span>}
              </span>
            </dd>
          </div>
        ))}
      </dl>
    </li>
  );
}

/** Study areas of the country on screen, with how well each ranking found the known gold there. */
export function RegionPanel({ onZoom }: { onZoom: (bbox: BBox) => void }) {
  const r = region();
  if (r.areas.length === 0) return null;
  return (
    <section className="group" aria-labelledby="h-areas">
      <h2 id="h-areas">Study areas</h2>
      {r.note && <p className="area-intro">{r.note}</p>}
      <ul className="area-list">
        {r.areas.map((a) => (
          <AreaCard key={a.id} area={a} onZoom={onZoom} />
        ))}
      </ul>
      <p className="area-foot">
        Bars: share of known gold systems found in the best 10% of land. White line: chance (10%). Brackets: 95% range.
      </p>
    </section>
  );
}
