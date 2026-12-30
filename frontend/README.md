# Earthmine web app

A one-page map viewer for the Earthmine API. React, TypeScript, Vite and MapLibre GL JS.
It only shows what the API sends. It holds no data of its own.

## Install

    node scripts/install-deps.mjs

Use this script, not `npm install`. The repo sits inside OneDrive, so the packages are installed in
`<EARTHMINE_DATA_DIR>/frontend_deps/node_modules` and `frontend/node_modules` is a link (junction) to that
folder. A plain `npm install` replaces the link with a real folder inside OneDrive. If that happens, delete
`frontend/node_modules` and run the script again. With no `EARTHMINE_DATA_DIR` set, the script does a normal
install.

## Run

    npm run dev        # http://localhost:5173, forwards /api to http://127.0.0.1:8000
    npm run typecheck  # tsc --noEmit
    npm run build      # type-check, then write frontend/dist (the API serves this folder at "/")

Start the API first. To point the dev server at another API address, set `EARTHMINE_API`, for example
`EARTHMINE_API=http://127.0.0.1:9000 npm run dev`.

## Layout

- `src/api/types.ts`: types for every API response. `src/api/client.ts`: the fetch client.
- `src/map/MapView.tsx`: the MapLibre map. `src/map/config.ts`: base maps, colours, layer names, zoom limits.
- `src/components/`: side panel, filters, target list, detail panel, compare tray, legend, export menu.
- `src/App.tsx`: picks the country. `src/RegionApp.tsx`: state and data loading for one country.
- `src/components/UploadPanel.tsx`: the "Your data" tab. `src/styles.css`: all styles, with CSS variables at the top.

## Notes

- Known gold is always a gold circle with a dark outline. AI targets are always cyan (greenfield) or
  magenta dashed (extension) outlines with a rank badge. The legend lists them under separate headings.
- Base maps: Esri World Imagery, and OpenStreetMap standard tiles (the dark map is the same tiles with the
  brightness turned over). The OpenStreetMap tile server is for light use only.
- If the API or one of its files is missing, the app says so and keeps working with what is there.
- The server must send `.js` and `.mjs` files as JavaScript (`text/javascript`). The map's worker is a
  module file in `dist/assets` and browsers refuse it with any other type.
