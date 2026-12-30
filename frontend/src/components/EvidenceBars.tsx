import type { Evidence } from '../api/types';
import { isModel } from '../region';
import { fmtValue, humanise, isNum } from '../lib/format';

/**
 * Evidence as bars around a centre line: right raises the score, left lowers it.
 * Bar length is relative to the strongest item in this list.
 */
export function EvidenceBars({ items }: { items: Evidence[] }) {
  const rows = items.filter((e) => e && isNum(e.contribution));
  if (rows.length === 0) {
    return <p className="muted">No evidence is recorded for this item.</p>;
  }
  const max = Math.max(...rows.map((e) => Math.abs(e.contribution)), 1e-12);

  return (
    <div className="evidence">
      <p className="evidence-caption">{isModel()
          ? 'Model associations, not proof of cause.'
          : 'Parts of the geology rule, compared with the average of the area. Not proof of gold.'}</p>
      <div className="evidence-key" aria-hidden="true">
        <span className="down">&minus; lowers score</span>
        <span className="up">raises score +</span>
      </div>
      <ul className="evidence-list">
        {rows.map((e, i) => {
          const up = e.contribution >= 0;
          const width = (Math.abs(e.contribution) / max) * 50;
          const label = e.label || humanise(e.feature);
          const amount = fmtValue(Math.abs(e.contribution));
          return (
            <li key={`${e.feature}-${i}`} className="evidence-row">
              <div className="evidence-head">
                <span className="evidence-label">{label}</span>
                {isNum(e.value) && (
                  <span className="evidence-value num" title="Value of this input here">
                    {fmtValue(e.value)}
                  </span>
                )}
              </div>
              <div
                className="evidence-track"
                role="img"
                aria-label={`${label} ${up ? 'raises' : 'lowers'} the score by ${amount}`}
              >
                <span className="evidence-axis" />
                <span
                  className={`evidence-bar ${up ? 'up' : 'down'}`}
                  style={up ? { left: '50%', width: `${width}%` } : { right: '50%', width: `${width}%` }}
                />
              </div>
              <div className="evidence-foot">
                <span className="muted">{e.group ? humanise(e.group) : ''}</span>
                <span className={`num ${up ? 'up' : 'down'}`}>
                  {up ? '+' : '\u2212'}
                  {amount}
                </span>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
