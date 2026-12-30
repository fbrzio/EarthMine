# Earthmine Gold

Gold prospectivity maps built from public geoscience data, with a web map to explore them.

Earthmine Gold takes open government maps (rock types, faults, magnetics, gravity, radiometrics, terrain,
satellite minerals) and ranks every 500 m square of land by how much it looks like the places where gold is
already known. It then groups the best squares into ranked target areas, explains what drove each score, and
shows everything in a browser map next to the public record of known mines and deposits.

The first and main study is orogenic gold in the Yilgarn Craton of Western Australia. Smaller studies cover
Italy and Peru.

> **Research only.** The scores are a relative ranking. They are not a probability of discovery, a resource
> estimate or drilling advice.

## What is in here

- **Data pipeline.** Scripts that download each public dataset, record its source, licence and checksum, clean
  it, and put everything on one 500 m grid.
- **Models.** A simple geology rule as the baseline, then Random Forest, XGBoost, LightGBM, an image network and
  about twenty other model types, all scored the same way.
- **Honest testing.** Land is split into 40 km blocks with a 10 km gap, so a model is never tested next to
  ground it trained on. Groups of nearby gold sites are never split between training and testing. Whole
  districts were set aside and scored once, after every choice was fixed.
- **Web app.** A FastAPI server and a React + MapLibre map: prospectivity, uncertainty and data-coverage layers,
  ranked targets with the evidence behind them, known gold shown separately from AI targets, filters, exports
  (CSV, GeoJSON, GeoParquet, GeoTIFF, PDF), and a "Your data" tab where you drop in your own points or lease
  outlines and get the model's reading of them.

## Results in short

The score is the share of hidden gold systems that fall inside the best 10% of land. A random map scores 10%.

| Study | Simple geology rule | Best model | Notes |
|---|---|---|---|
| Western Australia, inside the training region (1,461 gold systems) | 53% | 66% | The model clearly beats the rule here |
| Western Australia, two districts no model had seen (101 systems, scored once) | 50% | 47% | The model did **not** beat the rule on new ground |
| Italy, four district types | 11% to 32% | 26% to 45% | Weak but above chance; few known gold sites |
| Peru, unseen test district (46 systems) | 57% | 35% | The rule wins; the app shows the rule's ranking |

The plain reading: the models learn real patterns and rank land far better than chance, but on ground they have
never seen they have not yet beaten a transparent rule written by hand. The Western Australian map holds
1.7 million scored squares and 917 ranked target areas.

Full numbers, ranges and checks are in [docs/results.md](docs/results.md),
[docs/results_italy.md](docs/results_italy.md) and [docs/results_peru.md](docs/results_peru.md).

## Folder layout

| Folder | What it holds |
|---|---|
| `src/earthmine/` | The library: ingestion, cleaning, grid, features, training, validation, targets, API |
| `scripts/` | One script per pipeline step (`ingest_*`, `build_*`, `train_*`, `check_*`, `make_*`) |
| `configs/` | Study areas, the dataset list with licences, and the rules for what the model may use |
| `frontend/` | The web map (React, TypeScript, Vite, MapLibre) |
| `tests/` | Automated tests (177 at the last run) |
| `docs/` | Results, methods and data-source notes |
| `outputs/` | Result files, target lists and map pictures made by the scripts |
| `data/processed/app/`, `data/regions/` | The data the web app reads: known gold, samples, drillholes, geology, and the Italy and Peru results |
| `data/metadata/` | The record of every downloaded file (source and checksum). The raw downloads are not in Git |

## Setup

You need Python 3.12 with [uv](https://docs.astral.sh/uv/), and Node.js for the web map.

    uv sync
    uv run pytest

To rebuild the models (not needed for the app), copy `.env.example` to `.env` and set `EARTHMINE_DATA_DIR` to a
folder with plenty of space. The full download
is about 33 GB for Western Australia (29 GB of that is the optional 40 m magnetics).

Two optional extras: `uv pip install catboost` for the wider model comparison, and `uv sync --group image` for
the image model (PyTorch).

## Run the web app

    cd frontend
    node scripts/install-deps.mjs
    npm run build
    cd ..
    uv run python -m uvicorn earthmine.api.app:app --port 8000

Then open http://localhost:8000. Everything the app reads is included in this repository (about 260 MB), so it
runs straight after download. Leave `EARTHMINE_DATA_DIR` unset for this: when it is set, the app reads the known
gold, geology and country data from that folder instead.

## Rebuild the Western Australian model

Raw data is not in Git. These steps download it and rebuild the results:

    uv run python scripts/ingest_open_rasters.py
    uv run python scripts/ingest_wa_vectors.py
    uv run python scripts/ingest_wa_vectors.py expansion
    uv run python scripts/ingest_geophysics.py
    uv run python scripts/ingest_geophysics.py expansion
    uv run python -m earthmine.preprocessing.build_tables
    uv run python -m earthmine.preprocessing.build_tables norseman southern_cross murchison agnew_wiluna
    uv run python scripts/build_features.py
    uv run python scripts/build_area_features.py
    uv run python scripts/train_baselines.py tune      # then: checks, cellsize, final
    uv run python scripts/train_models.py compare      # then: improve, blend, zoo, robust
    uv run python scripts/make_map.py
    uv run python scripts/make_targets.py
    uv run python scripts/build_app_tables.py
    uv run python scripts/export_app_data.py           # refresh the app data kept in this repository

`scripts/ingest_mag40.py` downloads about 29 GB and is only needed for the 40 m magnetics test. Italy and Peru
have their own scripts (`ingest_italy.py`, `train_italy.py`, `italy_app.py`, `ingest_peru.py`, `peru_train.py`,
`peru_app.py`).

## Data and licences

All inputs are public. Each dataset's source and licence is recorded in `configs/datasets.yaml` (Australia) and
`configs/datasets_italy.yaml` (Italy); Peru's are in [docs/data_sources_peru.md](docs/data_sources_peru.md).

- Most Western Australian and Geoscience Australia data is Creative Commons Attribution 4.0.
- Some Italian datasets state no licence, and redistribution and commercial use of the Peruvian data are not
  cleared. Check every entry that is not marked `clear` before any commercial use.
- Company drilling and assay data is kept out of the main ("greenfield") model on purpose, so that the model
  cannot simply learn where people have already drilled. It feeds only a separate, clearly labelled
  "all evidence" model.

## Where to read more

- [docs/results.md](docs/results.md): Western Australia scores, the test plan, later experiments, the model card
- [docs/methods.md](docs/methods.md): what improves these models, how other groups work, what limits the score
- [docs/data_sources_australia.md](docs/data_sources_australia.md),
  [docs/data_sources_italy.md](docs/data_sources_italy.md),
  [docs/data_sources_peru.md](docs/data_sources_peru.md): every dataset that was looked at, with links
- [frontend/README.md](frontend/README.md): the web map
