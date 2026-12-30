import { useState } from 'react';
import type { RasterLayerInfo } from '../api/types';
import { isModel, region, targetWord } from '../region';
import { COLORS, lithClasses, type VectorLayerId } from '../map/config';
import type { RasterState } from '../map/MapView';
import { LegendBar, Swatch } from './Swatch';

interface MapLegendProps {
  rasterLayers: RasterLayerInfo[];
  rasterState: Record<string, RasterState>;
  vectorOn: Record<VectorLayerId, boolean>;
}

/** Legend on the map. It lists only what is switched on, and always keeps AI output and public records apart. */
export function MapLegend({ rasterLayers, rasterState, vectorOn }: MapLegendProps) {
  const [open, setOpen] = useState(true);
  const rasters = rasterLayers.filter((l) => rasterState[l.id]?.visible && l.legend);
  const anyRecord =
    vectorOn.deposits || vectorOn.geochem || vectorOn.drillholes || vectorOn.units || vectorOn.faults || vectorOn.tenements;
  const anyModel = vectorOn.targets || vectorOn.cells || rasters.length > 0;
  if (!anyRecord && !anyModel) return null;

  return (
    <section className="map-legend" aria-label="Map legend">
      <button type="button" className="legend-toggle" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        <span aria-hidden="true">{open ? '\u25be' : '\u25b8'}</span> Legend
      </button>
      {open && (
        <div className="legend-body">
          {anyModel && (
            <>
              <h3 className="legend-heading legend-heading-model">{isModel() ? 'Model output' : `From the ${region().method_name}`}</h3>
              <ul className="legend-list">
                {vectorOn.targets && (
                  <>
                    <li>
                      <Swatch kind="greenfield" />
                      <span>{targetWord()}, greenfield</span>
                    </li>
                    <li>
                      <Swatch kind="extension" />
                      <span>{targetWord()}, extension</span>
                    </li>
                    <li>
                      <span className="legend-rank" aria-hidden="true">
                        1
                      </span>
                      <span>Target rank (1 = best). Stronger fill = better rank.</span>
                    </li>
                  </>
                )}
                {vectorOn.cells && (
                  <li>
                    <Swatch kind="cells" />
                    <span>Cells passing the filters</span>
                  </li>
                )}
              </ul>
              {rasters.map((layer) => (
                <div className="legend-raster" key={layer.id}>
                  <p className="legend-title">{layer.title}</p>
                  <LegendBar legend={layer.legend} />
                </div>
              ))}
            </>
          )}

          {anyRecord && (
            <>
              <h3 className="legend-heading legend-heading-record">Public records</h3>
              <ul className="legend-list">
                {vectorOn.deposits && (
                  <li>
                    <Swatch kind="deposit" />
                    <span>Known gold (public record)</span>
                  </li>
                )}
                {vectorOn.geochem && (
                  <>
                    <li>
                      <Swatch kind="geochem" />
                      <span>Geochemistry sample, bigger = higher</span>
                    </li>
                    <li>
                      <span className="legend-dot" style={{ background: COLORS.geochemBelow }} aria-hidden="true" />
                      <span>Sample below the detection limit</span>
                    </li>
                  </>
                )}
                {vectorOn.drillholes && (
                  <li>
                    <Swatch kind="drillhole" />
                    <span>Drillhole collar</span>
                  </li>
                )}
                {vectorOn.faults && (
                  <>
                    <li>
                      <Swatch kind="fault" />
                      <span>Fault (thick = major)</span>
                    </li>
                    <li>
                      <span className="legend-line" style={{ background: COLORS.fold }} aria-hidden="true" />
                      <span>Fold</span>
                    </li>
                  </>
                )}
                {vectorOn.tenements && (
                  <li>
                    <Swatch kind="tenement" />
                    <span>Mining tenement</span>
                  </li>
                )}
              </ul>
              {vectorOn.units && (
                <details className="legend-details">
                  <summary>Rock classes</summary>
                  <ul className="legend-list legend-list-tight">
                    {lithClasses().map((c) => (
                      <li key={c.id}>
                        <span className="legend-square" style={{ background: c.color }} aria-hidden="true" />
                        <span>{c.label}</span>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </>
          )}
        </div>
      )}
    </section>
  );
}
