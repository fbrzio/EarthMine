import type { RasterLegend } from '../api/types';
import { fmtValue } from '../lib/format';
import { COLORS, FALLBACK_SCORE_COLORS, LITH_CLASSES } from '../map/config';

export type SwatchKind =
  | 'greenfield'
  | 'extension'
  | 'deposit'
  | 'cells'
  | 'geochem'
  | 'drillhole'
  | 'units'
  | 'fault'
  | 'tenement';

/** A small drawing of how a layer looks on the map. Decorative: the text next to it carries the meaning. */
export function Swatch({ kind }: { kind: SwatchKind }) {
  return (
    <svg className="swatch" width="20" height="14" viewBox="0 0 20 14" aria-hidden="true" focusable="false">
      {kind === 'greenfield' && (
        <rect
          x="2"
          y="2"
          width="16"
          height="10"
          rx="2"
          fill={COLORS.greenfield}
          fillOpacity="0.3"
          stroke={COLORS.greenfield}
          strokeWidth="2"
        />
      )}
      {kind === 'extension' && (
        <rect
          x="2"
          y="2"
          width="16"
          height="10"
          rx="2"
          fill={COLORS.extension}
          fillOpacity="0.3"
          stroke={COLORS.extension}
          strokeWidth="2"
          strokeDasharray="4 2.5"
        />
      )}
      {kind === 'deposit' && (
        <circle cx="10" cy="7" r="4.5" fill={COLORS.deposit} stroke={COLORS.depositOutline} strokeWidth="1.6" />
      )}
      {kind === 'cells' &&
        FALLBACK_SCORE_COLORS.slice(1).map((c, i) => (
          <circle key={c} cx={3.5 + i * 4.4} cy="7" r="2.1" fill={c} stroke="#0b0f14" strokeWidth="0.5" />
        ))}
      {kind === 'geochem' && (
        <>
          <circle cx="5" cy="8.5" r="2.4" fill={COLORS.geochem} stroke="#10160a" strokeWidth="0.8" />
          <circle cx="13.5" cy="7" r="4.6" fill={COLORS.geochem} stroke="#10160a" strokeWidth="0.8" />
        </>
      )}
      {kind === 'drillhole' && (
        <>
          <circle cx="5" cy="5" r="1.9" fill={COLORS.drillhole} stroke="#0b0f14" strokeWidth="0.8" />
          <circle cx="11" cy="9" r="1.9" fill={COLORS.drillhole} stroke="#0b0f14" strokeWidth="0.8" />
          <circle cx="16" cy="4.5" r="1.9" fill={COLORS.drillhole} stroke="#0b0f14" strokeWidth="0.8" />
        </>
      )}
      {kind === 'units' &&
        [0, 1, 2, 3].map((i) => (
          <rect
            key={i}
            x={1 + (i % 2) * 9}
            y={1 + Math.floor(i / 2) * 6}
            width="9"
            height="6"
            fill={LITH_CLASSES[[0, 2, 6, 4][i]!]!.color}
            fillOpacity="0.8"
          />
        ))}
      {kind === 'fault' && (
        <path d="M1 11 L7 6 L12 8 L19 2" fill="none" stroke={COLORS.fault} strokeWidth="2" strokeLinecap="round" />
      )}
      {kind === 'tenement' && (
        <rect
          x="2"
          y="2"
          width="16"
          height="10"
          fill="none"
          stroke={COLORS.tenement}
          strokeOpacity="0.8"
          strokeWidth="1.2"
          strokeDasharray="3 2"
        />
      )}
    </svg>
  );
}

const HEX = /^#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i;

/** Colour ramp of a model map with its lowest and highest value. */
export function LegendBar({ legend }: { legend: RasterLegend }) {
  const colors = legend.colors.filter((c) => HEX.test(c));
  const background =
    colors.length >= 2 ? `linear-gradient(to right, ${colors.join(', ')})` : (colors[0] ?? 'transparent');
  return (
    <div className="legend-bar">
      <div className="legend-ramp" style={{ background }} aria-hidden="true" />
      <div className="legend-ends">
        <span className="num">{fmtValue(legend.min)}</span>
        <span className="legend-label">{legend.label}</span>
        <span className="num">{fmtValue(legend.max)}</span>
      </div>
    </div>
  );
}
