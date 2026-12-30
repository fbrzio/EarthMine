import { type KeyboardEvent, type ReactNode, useRef } from 'react';

export type SidebarTab = 'layers' | 'targets' | 'data';

interface SidebarProps {
  tab: SidebarTab;
  onTab: (tab: SidebarTab) => void;
  targetCount: number | null;
  banner?: ReactNode;
  layers: ReactNode;
  targets: ReactNode;
  /** The "Your data" panel: upload a file and read the model's answer. */
  data: ReactNode;
  dataCount: number;
}

const ORDER: SidebarTab[] = ['layers', 'targets', 'data'];

/** Left panel with three tabs: layers, filters with the ranked target list, and the user's own data. */
export function Sidebar({ tab, onTab, targetCount, banner, layers, targets, data, dataCount }: SidebarProps) {
  const tabRefs = useRef<Partial<Record<SidebarTab, HTMLButtonElement | null>>>({});

  function onKeyDown(e: KeyboardEvent) {
    const i = ORDER.indexOf(tab);
    let next: SidebarTab | undefined;
    if (e.key === 'ArrowRight') next = ORDER[(i + 1) % ORDER.length];
    else if (e.key === 'ArrowLeft') next = ORDER[(i + ORDER.length - 1) % ORDER.length];
    else if (e.key === 'Home') next = ORDER[0];
    else if (e.key === 'End') next = ORDER[ORDER.length - 1];
    if (!next) return;
    e.preventDefault();
    onTab(next);
    tabRefs.current[next]?.focus();
  }

  const labels: Record<SidebarTab, string> = {
    layers: 'Layers',
    targets: targetCount === null ? 'Targets' : `Targets (${targetCount.toLocaleString('en-AU')})`,
    data: dataCount > 0 ? `Your data (${dataCount})` : 'Your data',
  };

  return (
    <aside className="sidebar" aria-label="Layers, targets and your data">
      {banner}
      <div className="tabs" role="tablist" aria-label="Side panel sections" onKeyDown={onKeyDown}>
        {ORDER.map((id) => (
          <button
            key={id}
            ref={(el) => {
              tabRefs.current[id] = el;
            }}
            type="button"
            role="tab"
            id={`tab-${id}`}
            className="tab"
            aria-selected={tab === id}
            aria-controls={`tabpanel-${id}`}
            tabIndex={tab === id ? 0 : -1}
            onClick={() => onTab(id)}
          >
            {labels[id]}
          </button>
        ))}
      </div>
      <div className="tabpanel" role="tabpanel" id="tabpanel-layers" aria-labelledby="tab-layers" hidden={tab !== 'layers'}>
        {layers}
      </div>
      <div
        className="tabpanel"
        role="tabpanel"
        id="tabpanel-targets"
        aria-labelledby="tab-targets"
        hidden={tab !== 'targets'}
      >
        {targets}
      </div>
      <div className="tabpanel" role="tabpanel" id="tabpanel-data" aria-labelledby="tab-data" hidden={tab !== 'data'}>
        {data}
      </div>
    </aside>
  );
}
