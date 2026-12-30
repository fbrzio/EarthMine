import { useCallback, useEffect, useState } from 'react';
import { api, isAbort } from './api/client';
import type { RegionInfo } from './api/types';
import { HOME_REGION, putRegionInAddress, regionFromAddress, setRegion } from './region';
import { RegionApp } from './RegionApp';

/** Picks the country and shows the app for it. */
export function App() {
  const [regions, setRegions] = useState<RegionInfo[]>([HOME_REGION]);
  // Null while the address names another country and the server has not yet said how to reach it.
  const [id, setId] = useState<string | null>(() => {
    const asked = regionFromAddress();
    return asked && asked !== HOME_REGION.id ? null : HOME_REGION.id;
  });

  const choose = useCallback((next: RegionInfo) => {
    setRegion(next);
    putRegionInAddress(next.id);
    setId(next.id);
  }, []);

  useEffect(() => {
    const ctrl = new AbortController();
    api.regions(ctrl.signal).then(
      (list) => {
        if (ctrl.signal.aborted) return;
        setRegions(list);
        const asked = regionFromAddress();
        if (asked && asked !== HOME_REGION.id) choose(list.find((r) => r.id === asked) ?? HOME_REGION);
      },
      (err: unknown) => {
        // An older or silent server: carry on with the first country. Its own panels report any fault.
        if (!ctrl.signal.aborted && !isAbort(err)) choose(HOME_REGION);
      },
    );
    return () => ctrl.abort();
  }, [choose]);

  if (id === null) {
    return (
      <div className="boot" role="status">
        <div>
          <b>Earthmine</b>Loading the map
          <i />
        </div>
      </div>
    );
  }
  return (
    <RegionApp
      key={id}
      regions={regions}
      onRegion={(next) => {
        const found = regions.find((r) => r.id === next);
        if (found) choose(found);
      }}
    />
  );
}
