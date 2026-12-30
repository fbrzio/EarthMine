import type { ReactNode } from 'react';
import { targetPdfUrl } from '../api/client';
import type { CellProperties, Evidence, TargetFeature } from '../api/types';
import { asList, fmt, fmtInt, fmtLatLon, fmtShare, fmtValue, humanise, isNum } from '../lib/format';
import { isHome, isModel, outputWord, ranksPerArea, region, targetWord } from '../region';
import { KIND_HELP, KIND_LABEL, MAX_COMPARE } from '../map/config';
import { cellWord, describeHit, hitKindLabel, hitName, lithLabel, type MapHit, structureLabel } from '../map/describe';
import type { CellSelection, RecordSelection, Selection, TargetSelection } from '../state';
import { EvidenceBars } from './EvidenceBars';

interface DetailPanelProps {
  selection: Selection;
  compareIds: string[];
  onClose: () => void;
  onToggleCompare: (feature: TargetFeature) => void;
  onZoomToTarget: (feature: TargetFeature) => void;
  onInspectCell: (lon: number, lat: number) => void;
}

export function DetailPanel(props: DetailPanelProps) {
  const { selection, onClose } = props;
  return (
    <aside className="detail" aria-label="Selected item">
      <button type="button" className="icon-btn detail-close" onClick={onClose} aria-label="Close this panel">
        <span aria-hidden="true">&times;</span>
      </button>
      <div className="detail-body">
        {selection.type === 'target' && <TargetDetail {...props} selection={selection} />}
        {selection.type === 'cell' && <CellDetailView selection={selection} />}
        {selection.type === 'record' && <RecordDetail selection={selection} />}
      </div>
    </aside>
  );
}

const RANK_HELP = () =>
  ranksPerArea()
    ? 'Rank of land inside its own study area, from 0 to 1. 1 is the best.'
    : 'Rank of land from 0 to 1. 1 is the most prospective.';

function Fact({ label, help, children }: { label: string; help?: string; children: ReactNode }) {
  return (
    <div className="fact">
      <dt>{label}</dt>
      <dd>{children}</dd>
      {help && <dd className="fact-help">{help}</dd>}
    </div>
  );
}

function AlsoHere({ hits }: { hits: MapHit[] }) {
  if (hits.length === 0) return null;
  return (
    <section className="detail-section">
      <h3>Also at this point</h3>
      <ul className="plain-list">
        {hits.map((h) => (
          <li key={h.layer}>{describeHit(h)}</li>
        ))}
      </ul>
    </section>
  );
}

/* ---------- AI target ---------- */

function TargetDetail(props: DetailPanelProps & { selection: TargetSelection }) {
  const { selection, compareIds, onToggleCompare, onZoomToTarget, onInspectCell } = props;
  const feature = selection.feature;
  const p = feature.properties;
  const kind = p.kind === 'extension' ? 'extension' : 'greenfield';
  const tenements = asList<string>(p.tenements);
  const evidence = asList<Evidence>(p.evidence);
  const inCompare = compareIds.includes(p.target_id);
  const compareFull = compareIds.length >= MAX_COMPARE;
  const click = selection.click;

  return (
    <>
      <header className="detail-head">
        <p className="eyebrow eyebrow-target">
          {targetWord()} ({outputWord()})
        </p>
        <h2>{p.target_id}</h2>
        <div className="chips">
          <span className="chip">Rank {fmtInt(p.rank)}</span>
          <span className={`chip chip-${kind}`} title={KIND_HELP[kind]}>
            {KIND_LABEL[kind]}
          </span>
          {(isHome() || p.data_quality) && (
            <span className={`chip chip-quality-${p.data_quality}`}>Data quality: {p.data_quality ?? 'unknown'}</span>
          )}
        </div>
      </header>

      <dl className="facts">
        <Fact label="Best score" help={RANK_HELP()}>
          <span className="num big">{fmt(p.score_max, 3)}</span>
        </Fact>
        <Fact label="Mean score">
          <span className="num big">{fmt(p.score_mean, 3)}</span>
        </Fact>
        {(isHome() || isNum(p.uncertainty)) && (
          <Fact label="Uncertainty" help="How much the rank moves between model runs, 0 to 0.5. Lower is steadier.">
            <span className="num">{fmt(p.uncertainty, 3)}</span>
          </Fact>
        )}
        <Fact label="Area">
          <span className="num">{fmt(p.area_km2, 2)} km&sup2;</span>{' '}
          <span className="muted">({fmtInt(p.n_cells)} cells)</span>
        </Fact>
        <Fact label="Known gold inside">
          <span className="num">{fmtInt(p.known_gold_inside)}</span>
        </Fact>
        <Fact label="Nearest known gold">
          <span className="num">{isNum(p.nearest_known_gold_km) ? `${fmt(p.nearest_known_gold_km, 1)} km` : '\u2014'}</span>
        </Fact>
        {(isHome() || isNum(p.drillholes_within_2km)) && (
          <Fact label="Drillholes within 2 km">
            <span className="num">{fmtInt(p.drillholes_within_2km)}</span>
          </Fact>
        )}
        <Fact label="Data coverage">
          <span className="num">{fmtShare(p.coverage)}</span>
        </Fact>
        {(isHome() || isNum(p.ood_share)) && (
          <Fact label="Inputs outside training range">
            <span className="num">{fmtShare(p.ood_share)}</span>
          </Fact>
        )}
        <Fact label="Best cell (lat, lon)">
          <span className="num">{isNum(p.lat) && isNum(p.lon) ? fmtLatLon(p.lat, p.lon) : '\u2014'}</span>
        </Fact>
        {(isHome() || tenements.length > 0) && (
          <div className="fact fact-wide">
            <dt>Tenements</dt>
            <dd>{tenements.length ? tenements.join(', ') : 'None listed'}</dd>
          </div>
        )}
      </dl>

      <section className="detail-section">
        <h3>What moves the score here</h3>
        <EvidenceBars items={evidence} />
      </section>

      <section className="detail-section">
        <h3>Recommended next step</h3>
        <p>{p.recommended_next_step || 'None given.'}</p>
      </section>

      <div className="detail-actions">
        <a className="btn btn-primary" href={targetPdfUrl(p.target_id)} download={`${p.target_id}.pdf`}>
          Download PDF
        </a>
        <button
          type="button"
          className="btn"
          aria-pressed={inCompare}
          disabled={!inCompare && compareFull}
          title={!inCompare && compareFull ? `Compare holds up to ${MAX_COMPARE} targets` : undefined}
          onClick={() => onToggleCompare(feature)}
        >
          {inCompare ? 'Remove from compare' : 'Add to compare'}
        </button>
        <button type="button" className="btn btn-quiet" onClick={() => onZoomToTarget(feature)}>
          Zoom to target
        </button>
        {click && (
          <button type="button" className="btn btn-quiet" onClick={() => onInspectCell(click.lon, click.lat)}>
            Show the cell I clicked
          </button>
        )}
      </div>

      <AlsoHere hits={selection.also} />
      {p.model_version && <p className="muted small">Model version {p.model_version}</p>}
    </>
  );
}

/* ---------- Model cell ---------- */

function CellDetailView({ selection }: { selection: CellSelection }) {
  const cell: CellProperties | null = selection.detail ?? selection.summary;
  const position = fmtLatLon(selection.lat, selection.lon);

  if (!cell) {
    return (
      <>
        <header className="detail-head">
          <p className="eyebrow eyebrow-cell">{cellWord()}</p>
          <h2>
            {selection.status === 'loading'
              ? 'Looking up this cell\u2026'
              : selection.status === 'error'
                ? 'Cell lookup failed'
                : 'No cell here'}
          </h2>
        </header>
        {selection.status === 'none' && (
          <p>There is no scored cell at this point. It is probably outside the area that was studied.</p>
        )}
        {selection.status === 'error' && <p className="notice notice-error">{selection.message}</p>}
        <p className="muted small">Clicked at {position}</p>
        <AlsoHere hits={selection.also} />
      </>
    );
  }

  return (
    <>
      <header className="detail-head">
        <p className="eyebrow eyebrow-cell">{cellWord()}</p>
        <h2>Cell {cell.cell_id}</h2>
      </header>
      <dl className="facts">
        <Fact label="Score" help={RANK_HELP()}>
          <span className="num big">{fmt(cell.score, 3)}</span>
        </Fact>
        {isModel() ? (
          <Fact label="Uncertainty" help="How much the rank moves between model runs, 0 to 0.5. Lower is steadier.">
            <span className="num big">{fmt(cell.uncertainty, 3)}</span>
          </Fact>
        ) : (
          <Fact label="AI model score" help="The AI model's rank of the same land, for comparison.">
            <span className="num big">{fmt(selection.detail?.ai_score ?? null, 3)}</span>
          </Fact>
        )}
        <Fact label="Data coverage">
          <span className="num">{fmtShare(cell.coverage)}</span>
        </Fact>
        {(isHome() || isNum(cell.ood_share)) && (
          <Fact label="Inputs outside training range">
            <span className="num">{fmtShare(cell.ood_share)}</span>
          </Fact>
        )}
        <div className="fact fact-wide">
          <dt>Cell centre (lat, lon)</dt>
          <dd className="num">{position}</dd>
        </div>
      </dl>

      <section className="detail-section">
        <h3>What moves the score here</h3>
        {selection.status === 'loading' && <p className="muted">Loading the evidence&hellip;</p>}
        {selection.detail && <EvidenceBars items={asList<Evidence>(selection.detail.evidence)} />}
        {selection.status !== 'loading' && !selection.detail && (
          <p className="notice">{selection.message ?? 'No evidence is available for this cell.'}</p>
        )}
      </section>
      <AlsoHere hits={selection.also} />
    </>
  );
}

/* ---------- Public record or map feature ---------- */

const FIELD_LABEL: Record<string, string> = {
  site_code: 'Site code',
  name: 'Name',
  site_title: 'Name',
  site_type: 'Site type',
  site_subtype: 'Site subtype',
  record_class: 'Record class',
  commodity: 'Commodity',
  target_commodity: 'Commodity',
  sampleid: 'Sample ID',
  sampletype: 'Sample type',
  value_ppm: 'Value (ppm)',
  qualifier: 'Reading',
  collarid: 'Collar ID',
  holetype: 'Hole type',
  maxdepth: 'Greatest depth (m)',
  lith_class: 'Rock class',
  code: 'Map code',
  unitname: 'Unit name',
  structure_class: 'Structure type',
  tenement_id: 'Tenement ID',
};

function fieldValue(key: string, value: unknown): string {
  if (key === 'qualifier') return value === '<' ? 'Below the detection limit' : value === '=' ? 'Measured' : String(value);
  if (key === 'lith_class') return lithLabel(value);
  if (key === 'structure_class') return structureLabel(value);
  if (key === 'record_class' || key === 'site_type' || key === 'site_subtype') return humanise(String(value));
  if (isNum(value)) return Number.isInteger(value) ? String(value) : fmtValue(value);
  return String(value);
}

function RecordDetail({ selection }: { selection: RecordSelection }) {
  const { hit } = selection;
  const rows = Object.entries(hit.properties)
    .filter(([, v]) => v !== null && v !== undefined && String(v).trim() !== '' && typeof v !== 'object')
    .slice(0, 24);

  return (
    <>
      <header className="detail-head">
        <p className={`eyebrow eyebrow-${hit.layer}`}>{hitKindLabel(hit.layer)}</p>
        <h2>{hitName(hit)}</h2>
      </header>
      {hit.layer === 'deposits' && (
        <p className="notice">A recorded site. Source: {region().register}. It is not a prediction.</p>
      )}
      <dl className="facts facts-single">
        {rows.map(([key, value]) => (
          <div className="fact" key={key}>
            <dt>{FIELD_LABEL[key] ?? humanise(key)}</dt>
            <dd>{fieldValue(key, value)}</dd>
          </div>
        ))}
        <div className="fact">
          <dt>Clicked at (lat, lon)</dt>
          <dd className="num">{fmtLatLon(selection.lat, selection.lon)}</dd>
        </div>
      </dl>
      <AlsoHere hits={selection.also} />
    </>
  );
}
