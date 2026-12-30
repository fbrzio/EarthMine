import { type DragEvent, useRef, useState } from 'react';
import type { Analysis, ScoreBand, UploadAreaFeature, UploadPointFeature } from '../api/types';
import { fmt, fmtInt, fmtShare, fmtValue, isNum } from '../lib/format';
import { isHome, isModel, scorer, targetWord } from '../region';
import type { Upload } from '../state';

interface UploadPanelProps {
  uploads: Upload[];
  /** Name of the file being analysed, or null. */
  busy: string | null;
  error: string | null;
  onFile: (file: File) => void;
  onToggle: (id: number) => void;
  onRemove: (id: number) => void;
  onZoom: (id: number) => void;
  /** Fly to a place and show what the model says there. */
  onInspect: (lon: number, lat: number) => void;
  onTarget: (targetId: string) => void;
}

const ACCEPT = '.csv,.txt,.tsv,.geojson,.json,.zip,.gpkg,.kml';
const ROWS_STEP = 50;

const BAND_LABEL: Record<ScoreBand, string> = {
  'very high': 'Very high',
  high: 'High',
  moderate: 'Moderate',
  low: 'Low',
  'not scored': 'Not scored',
};

function bandClass(band: ScoreBand): string {
  return `band band-${band.replace(' ', '-')}`;
}

/** "top 2.4%" for a score of 0.976. */
function topText(score: number | null | undefined): string {
  if (!isNum(score)) return '\u2014';
  const top = Math.max(0.01, (1 - score) * 100);
  return `top ${top < 10 ? top.toFixed(1) : top.toFixed(0)}%`;
}

function csvCell(v: unknown): string {
  if (v === null || v === undefined) return '';
  const s = Array.isArray(v) ? v.join('; ') : String(v);
  return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

/** The analysis as a spreadsheet table, built in the browser from the answer already received. */
function toCsv(a: Analysis): string {
  const lines: string[] = [];
  if (a.points) {
    const keys = Array.from(new Set(a.points.features.flatMap((f) => Object.keys(f.properties))));
    lines.push(['longitude', 'latitude', ...keys].join(','));
    for (const f of a.points.features) {
      const [lon, lat] = f.geometry.coordinates;
      lines.push([lon, lat, ...keys.map((k) => csvCell(f.properties[k]))].join(','));
    }
  }
  if (a.areas) {
    if (lines.length) lines.push('');
    const keys = Array.from(new Set(a.areas.features.flatMap((f) => Object.keys(f.properties))));
    lines.push(keys.join(','));
    for (const f of a.areas.features) {
      lines.push(keys.map((k) => csvCell((f.properties as unknown as Record<string, unknown>)[k])).join(','));
    }
  }
  lines.push('', csvCell(`Model: ${a.model_version ?? 'unknown'}. ${a.disclaimer}`));
  return lines.join('\n');
}

function download(a: Analysis) {
  const url = URL.createObjectURL(new Blob([toCsv(a)], { type: 'text/csv;charset=utf-8' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = `${a.name.replace(/\.[^.]+$/, '')}_earthmine.csv`;
  link.click();
  URL.revokeObjectURL(url);
}

function Stat({ label, value, help }: { label: string; value: string; help?: string }) {
  return (
    <div className="stat" title={help}>
      <span className="stat-value num">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  );
}

function PointRows({ features, onInspect }: { features: UploadPointFeature[]; onInspect: UploadPanelProps['onInspect'] }) {
  const [shown, setShown] = useState(ROWS_STEP);
  const rows = features.slice(0, shown);
  return (
    <>
      <div className="target-table-wrap">
        <table className="target-table upload-table">
          <caption className="sr-only">Your locations, best rank first. Choose one to see it on the map.</caption>
          <thead>
            <tr>
              <th scope="col">Location</th>
              <th scope="col">{isModel() ? 'Model rank' : 'Land rank'}</th>
              <th scope="col">Reading</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((f, i) => {
              const p = f.properties;
              const [lon, lat] = f.geometry.coordinates;
              return (
                <tr key={`${p.name}-${i}`}>
                  <td>
                    <button type="button" className="row-btn" onClick={() => onInspect(lon!, lat!)}>
                      {p.name}
                    </button>
                    {p.inside_target && <span className="tag">in {p.nearest_target}</span>}
                  </td>
                  <td className="num">{topText(p.score)}</td>
                  <td>
                    <span className={bandClass(p.band)}>{BAND_LABEL[p.band] ?? p.band}</span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {features.length > shown && (
        <button type="button" className="link-btn" onClick={() => setShown((n) => n + ROWS_STEP * 4)}>
          Show more ({fmtInt(features.length - shown)} left)
        </button>
      )}
    </>
  );
}

function AreaRows({
  features,
  onInspect,
  onTarget,
}: {
  features: UploadAreaFeature[];
  onInspect: UploadPanelProps['onInspect'];
  onTarget: UploadPanelProps['onTarget'];
}) {
  return (
    <ul className="area-list">
      {features.map((f, i) => {
        const p = f.properties;
        return (
          <li key={`${p.name}-${i}`} className="area-card">
            <div className="area-head">
              <strong>{p.name}</strong>
              <span className={bandClass(p.band)}>{BAND_LABEL[p.band] ?? p.band}</span>
            </div>
            <dl className="area-facts">
              <div>
                <dt>Area</dt>
                <dd className="num">{fmtValue(p.area_km2)} km&sup2;</dd>
              </div>
              <div>
                <dt>Best cell</dt>
                <dd className="num">{topText(p.score_max)}</dd>
              </div>
              <div>
                <dt>In best 10% of land</dt>
                <dd className="num">{fmtShare(p.top_10)}</dd>
              </div>
              <div>
                <dt>Known gold inside</dt>
                <dd className="num">{fmtInt(p.known_gold_inside)}</dd>
              </div>
            </dl>
            {p.share_scored < 0.5 && (
              <p className="layer-status tone-warn">Only {fmtShare(p.share_scored)} of this area is on scored land.</p>
            )}
            {p.targets.length > 0 && (
              <p className="area-targets">
                {targetWord()}s inside:{' '}
                {p.targets.slice(0, 8).map((id) => (
                  <button key={id} type="button" className="link-btn" onClick={() => onTarget(id)}>
                    {id}
                  </button>
                ))}
                {p.targets.length > 8 && <span className="muted"> and {p.targets.length - 8} more</span>}
              </p>
            )}
            {isNum(p.best_lon) && isNum(p.best_lat) && (
              <button type="button" className="link-btn" onClick={() => onInspect(p.best_lon!, p.best_lat!)}>
                Show its best cell
              </button>
            )}
          </li>
        );
      })}
    </ul>
  );
}

function Result({ upload, ...on }: { upload: Upload } & Omit<UploadPanelProps, 'uploads' | 'busy' | 'error' | 'onFile'>) {
  const a = upload.analysis;
  const s = a.summary;
  const expected = 0.1;
  const lift = isNum(s.top_10) ? s.top_10 / expected : null;
  return (
    <article className="upload-card">
      <header className="upload-head">
        <label className="check upload-name" title="Show or hide on the map">
          <input type="checkbox" checked={upload.visible} onChange={() => on.onToggle(upload.id)} />
          <span className="check-title">{a.name}</span>
        </label>
        <button type="button" className="icon-btn" onClick={() => on.onRemove(upload.id)} aria-label={`Remove ${a.name}`}>
          <span aria-hidden="true">&times;</span>
        </button>
      </header>

      <p className="upload-reading">{s.reading}</p>

      {s.scored > 0 && (
        <div className="stats">
          <Stat
            label={a.kind === 'areas' ? 'Scored cells' : 'On scored land'}
            value={a.kind === 'areas' ? fmtInt(s.scored) : `${fmtInt(s.scored)} / ${fmtInt(s.items)}`}
          />
          <Stat label="In best 10%" value={fmtShare(s.top_10)} help="Picking land at random gives 10%." />
          <Stat
            label="Against chance"
            value={isNum(lift) ? `${lift >= 10 ? lift.toFixed(0) : lift.toFixed(1)}\u00d7` : '\u2014'}
            help="Share in the best 10% of land, divided by the 10% that random land would give."
          />
          <Stat label="Best" value={topText(s.score_max)} />
        </div>
      )}

      {s.scored > 0 && (
        <div className="share-bars" aria-label="Share of your data in the best land">
          {([1, 5, 10, 20] as const).map((t) => {
            const v = s[`top_${t}`];
            return (
              <div key={t} className="share-row">
                <span className="share-label">Best {t}%</span>
                <span className="share-track">
                  <span className="share-fill" style={{ width: `${Math.round((v ?? 0) * 100)}%` }} />
                  <span className="share-chance" style={{ left: `${t}%` }} title={`Chance: ${t}%`} />
                </span>
                <span className="num share-value">{fmtShare(v)}</span>
              </div>
            );
          })}
          <p className="layer-note">The white mark is what random land would give.</p>
        </div>
      )}

      {a.columns.length > 0 && (
        <section className="detail-section">
          <h3>Your numbers against the {scorer()}</h3>
          <ul className="plain-list">
            {a.columns.map((c) => (
              <li key={c.column}>
                <strong>{c.column}</strong>
                <span className="muted">
                  {' '}
                  ({fmtInt(c.n)} values, median {fmtValue(c.median)}, highest {fmtValue(c.max)})
                </span>
                <br />
                {c.reading}
                {isNum(c.spearman) && <span className="muted"> Rank link {fmt(c.spearman, 2)} (from -1 to 1).</span>}
              </li>
            ))}
          </ul>
        </section>
      )}

      {a.points && a.points.features.length > 0 && (
        <PointRows features={a.points.features} onInspect={on.onInspect} />
      )}
      {a.areas && a.areas.features.length > 0 && (
        <AreaRows features={a.areas.features} onInspect={on.onInspect} onTarget={on.onTarget} />
      )}

      {a.notes.length > 0 && (
        <ul className="upload-notes">
          {a.notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      )}

      <div className="detail-actions">
        <button type="button" className="btn" onClick={() => on.onZoom(upload.id)}>
          Zoom to it
        </button>
        <button type="button" className="btn" onClick={() => download(a)}>
          Download results (CSV)
        </button>
      </div>
    </article>
  );
}

/** "Your data": drop a file, and the app reads it, scores it against the model map and explains the result. */
export function UploadPanel({ uploads, busy, error, onFile, ...on }: UploadPanelProps) {
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);

  function drop(e: DragEvent) {
    e.preventDefault();
    e.stopPropagation();
    setOver(false);
    const file = e.dataTransfer.files[0];
    if (file) onFile(file);
  }

  return (
    <div className="panel-stack">
      <section className="group" aria-labelledby="h-upload">
        <h2 id="h-upload">Add your data</h2>
        <div
          className="dropzone"
          data-over={over}
          data-busy={busy !== null}
          onDragOver={(e) => {
            e.preventDefault();
            setOver(true);
          }}
          onDragLeave={() => setOver(false)}
          onDrop={drop}
        >
          {busy !== null ? (
            <>
              <span className="spinner" aria-hidden="true" />
              <p role="status">
                Reading and scoring <strong>{busy}</strong>&hellip;
              </p>
            </>
          ) : (
            <>
              <p className="dropzone-title">Drop a file here</p>
              <p className="layer-note">
                Sample or drillhole locations, targets of your own, or lease outlines. The {scorer()}&rsquo;s prediction
                for each one comes back in a few seconds.
              </p>
              <button type="button" className="btn btn-primary" onClick={() => input.current?.click()}>
                Choose a file
              </button>
            </>
          )}
          <input
            ref={input}
            type="file"
            accept={ACCEPT}
            hidden
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) onFile(file);
              e.target.value = '';
            }}
          />
        </div>
        {error && (
          <p className="notice notice-error" role="alert">
            {error}
          </p>
        )}
        <details className="upload-help">
          <summary>What files work?</summary>
          <ul className="plain-list">
            <li>
              <strong>Table (CSV)</strong> with columns named <span className="num">latitude</span> and{' '}
              <span className="num">longitude</span>, or {isHome() ? 'MGA' : 'UTM'} <span className="num">easting</span> and{' '}
              <span className="num">northing</span>. Other number columns, such as assays, are compared with the
              {scorer()}.
            </li>
            <li>
              <strong>GeoJSON</strong>, a <strong>zipped shapefile</strong>, GeoPackage or KML, with points, lines
              or areas.
            </li>
            <li>Up to 25 MB, 200,000 points or 300 areas in one file.</li>
          </ul>
          <p className="layer-note">
            The prediction is the {scorer()}&rsquo;s rank of the land at each place. Your values are compared with it;
            they do not change it. The file is read by the Earthmine server on this computer and is not
            saved.
          </p>
        </details>
      </section>

      {uploads.length > 0 && (
        <section className="group" aria-labelledby="h-results">
          <h2 id="h-results">Results</h2>
          <div className="upload-list">
            {uploads.map((u) => (
              <Result key={u.id} upload={u} {...on} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
