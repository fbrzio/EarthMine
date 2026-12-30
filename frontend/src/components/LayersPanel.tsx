import type { RasterLayerInfo } from '../api/types';
import type { ReactNode } from 'react';
import { isModel } from '../region';
import {
  BASEMAPS,
  type BasemapId,
  GEOCHEM_ELEMENTS,
  layerText,
  VECTOR_LAYERS,
  type VectorLayerId,
} from '../map/config';
import type { RasterState } from '../map/MapView';
import type { LayerStatus } from '../state';
import { LegendBar, Swatch, type SwatchKind } from './Swatch';

interface LayersPanelProps {
  basemap: BasemapId;
  onBasemap: (id: BasemapId) => void;
  rasterLayers: RasterLayerInfo[];
  rasterState: Record<string, RasterState>;
  rasterErrors: Record<string, boolean>;
  /** Shown instead of the list while the model maps load, or when there are none. */
  rasterNotice: LayerStatus | null;
  onRaster: (id: string, patch: Partial<RasterState>) => void;
  vectorOn: Record<VectorLayerId, boolean>;
  onVector: (id: VectorLayerId, on: boolean) => void;
  vectorStatus: Record<VectorLayerId, LayerStatus | null>;
  element: string;
  onElement: (id: string) => void;
  /** Layers this country has no data for. */
  hidden: VectorLayerId[];
  /** Shown first: the country's study areas. */
  top?: ReactNode;
}

const SWATCHES: Record<VectorLayerId, SwatchKind[]> = {
  targets: ['greenfield', 'extension'],
  deposits: ['deposit'],
  cells: ['cells'],
  geochem: ['geochem'],
  drillholes: ['drillhole'],
  units: ['units'],
  faults: ['fault'],
  tenements: ['tenement'],
};

export function LayersPanel(props: LayersPanelProps) {
  const { basemap, onBasemap, rasterLayers, rasterState, rasterErrors, rasterNotice, onRaster } = props;
  const { vectorOn, onVector, vectorStatus, element, onElement } = props;

  return (
    <div className="panel-stack">
      {props.top}
      <section className="group" aria-labelledby="h-model-maps">
        <h2 id="h-model-maps">{isModel() ? 'Model maps' : 'Ranking maps'}</h2>
        {rasterNotice && (
          <p className={`notice notice-${rasterNotice.tone}`} role="status">
            {rasterNotice.text}
          </p>
        )}
        <ul className="layer-list">
          {rasterLayers.map((layer) => {
            const state = rasterState[layer.id] ?? { visible: false, opacity: 1 };
            const percent = Math.round(state.opacity * 100);
            return (
              <li key={layer.id} className="layer">
                <label className="check">
                  <input
                    type="checkbox"
                    checked={state.visible}
                    onChange={(e) => onRaster(layer.id, { visible: e.target.checked })}
                  />
                  <span className="check-title">{layer.title}</span>
                </label>
                {layer.description && <p className="layer-note">{layer.description}</p>}
                {state.visible && (
                  <div className="layer-extra">
                    <label className="slider-row">
                      <span>Opacity</span>
                      <input
                        type="range"
                        min={0}
                        max={1}
                        step={0.05}
                        value={state.opacity}
                        aria-valuetext={`${percent} percent`}
                        onChange={(e) => onRaster(layer.id, { opacity: Number(e.target.value) })}
                      />
                      <output className="num">{percent}%</output>
                    </label>
                    {layer.legend && <LegendBar legend={layer.legend} />}
                    {rasterErrors[layer.id] && (
                      <p className="layer-status tone-error" role="status">
                        This map image could not be loaded.
                      </p>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      </section>

      <section className="group" aria-labelledby="h-map-layers">
        <h2 id="h-map-layers">Map layers</h2>
        <ul className="layer-list">
          {VECTOR_LAYERS.filter((l) => !props.hidden.includes(l.id)).map((layer) => {
            const words = layerText(layer);
            const status = vectorStatus[layer.id];
            return (
              <li key={layer.id} className="layer">
                <label className="check">
                  <input
                    type="checkbox"
                    checked={vectorOn[layer.id]}
                    onChange={(e) => onVector(layer.id, e.target.checked)}
                  />
                  <span className="swatches">
                    {SWATCHES[layer.id].map((kind) => (
                      <Swatch key={kind} kind={kind} />
                    ))}
                  </span>
                  <span className="check-title">{words.title}</span>
                </label>
                <p className="layer-note">{words.note}</p>
                {layer.id === 'geochem' && vectorOn.geochem && (
                  <label className="select-row">
                    <span>Element</span>
                    <select value={element} onChange={(e) => onElement(e.target.value)}>
                      {GEOCHEM_ELEMENTS.map((el) => (
                        <option key={el.id} value={el.id}>
                          {el.label}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                {status && (
                  <p className={`layer-status tone-${status.tone}`} role="status">
                    {status.text}
                  </p>
                )}
              </li>
            );
          })}
        </ul>
      </section>

      <section className="group" aria-labelledby="h-basemap">
        <h2 id="h-basemap">Base map</h2>
        <div className="segmented" role="radiogroup" aria-labelledby="h-basemap">
          {BASEMAPS.map((b) => (
            <label key={b.id} className={`segment ${basemap === b.id ? 'is-on' : ''}`}>
              <input
                type="radio"
                name="basemap"
                value={b.id}
                checked={basemap === b.id}
                onChange={() => onBasemap(b.id)}
              />
              <span>{b.label}</span>
            </label>
          ))}
        </div>
      </section>
    </div>
  );
}
