"""Company drilling and assay tables: splitting the dump, cleaning values, and the grid windows."""
import importlib.util
import zipfile

import duckdb
import numpy as np
import pandas as pd
import pytest
from pyproj import Transformer

from earthmine import config


def script(name):
    spec = importlib.util.spec_from_file_location(name, config.ROOT / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def ingest():
    return script("ingest_wamex_tables")


@pytest.fixture(scope="module")
def build():
    return script("build_evidence_features")


DUMP = (b'-- x\nSET a;\n\nCOPY public."A" ("Id", "b") FROM stdin;\n1\tx\n2\t\\N\n\\.\n\n\n'
        b"COPY public.empty (c) FROM stdin;\n\\.\n\nCOPY public.\"B\" (c) FROM stdin;\n9\n\\.\n\n-- end\n")


@pytest.mark.parametrize("chunk", [1, 2, 3, 5, 7, 16, 64, 4096])
def test_split_keeps_every_row_whatever_the_chunk_size(ingest, tmp_path, monkeypatch, chunk):
    z = tmp_path / "dump.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("dump.sql", DUMP)
    monkeypatch.setattr(ingest, "ZIP", z)
    monkeypatch.setattr(ingest, "SCRATCH", tmp_path / "out")
    monkeypatch.setattr(ingest, "CHUNK", chunk)
    ingest.split()
    assert (tmp_path / "out" / "A.tsv").read_bytes() == b"Id\tb\n1\tx\n2\t\\N\n"
    assert (tmp_path / "out" / "empty.tsv").read_bytes() == b"c\n"
    assert (tmp_path / "out" / "B.tsv").read_bytes() == b"c\n9\n"


def test_split_refuses_a_dump_that_ends_inside_a_table(ingest, tmp_path, monkeypatch):
    z = tmp_path / "dump.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("dump.sql", DUMP[:60])
    monkeypatch.setattr(ingest, "ZIP", z)
    monkeypatch.setattr(ingest, "SCRATCH", tmp_path / "out")
    with pytest.raises(ValueError):
        ingest.split()


def test_assay_cleaning(ingest):
    con = duckdb.connect()
    con.execute('CREATE TABLE t ("Au_PPM" VARCHAR, "As_PPM" VARCHAR)')
    con.execute("INSERT INTO t VALUES ('1.5','20'),('-0.01','-5'),('0',NULL),('-5000','-9999'),"
                "('3000','2000000'),(NULL,'abc')")
    rows = con.execute(f"SELECT {ingest.clean('Au')}, {ingest.clean('As')} FROM t").fetchall()
    # a value; below the limit counts as 0; error codes, impossible values and text are missing
    assert rows == [(1.5, 20.0), (0.0, 0.0), (0.0, None), (None, None), (None, None), (None, None)]


def test_gold_given_in_ppb_is_found_by_report(build):
    r = pd.Series(["a"] * 12 + ["b"] * 12 + ["c"] * 3)
    v = pd.Series([5, 12, 30, 2, 1, 7, 150, 9, 3, 0, np.nan, 44]
                  + [0.02, 0.5, 1.37, 2.0, 0.01, 3.3, 0.2, 0.07, 12.4, 5.0, 0.9, 0.03] + [10, 20, 30.0])
    m = build.gold_in_ppb(r, v)
    assert m[:12].all()        # whole numbers throughout: parts per billion
    assert not m[12:24].any()  # decimals: true parts per million
    assert not m[24:].any()    # too few values to judge


def test_windows_on_the_grid(build):
    L = build.Lattice()
    g = L.g
    x0, y0 = g.x0 + 100 * g.cell + 10, g.y1 - 200 * g.cell - 10
    back = Transformer.from_crs(g.crs, "EPSG:4326", always_xy=True)
    lon, lat = back.transform(np.array([x0, x0 + 100, x0 + 2 * g.cell]), np.array([y0, y0 - 100, y0]))
    ok, i = L.place(lon, lat)
    assert ok.all() and i[0] == i[1] == 200 * g.ncol + 100 and i[2] == i[0] + 2
    n = L.window_sum(L.total(i), 3)
    assert n[200, 100] == pytest.approx(2) and n[200, 101] == pytest.approx(3) and n[200, 104] == pytest.approx(0)
    v = np.array([1.0, 5.0, 3.0])
    p = L.window_peak(L.peak(i, v), 3)
    assert p[200, 100] == 5 and p[200, 103] == 3 and np.isnan(p[200, 105])
    m = L.window_mean(i, v, 3)
    assert m[200, 101] == pytest.approx(3) and np.isnan(m[210, 100])
    d = L.distance(i)
    assert d[200, 100] == 0 and d[200, 101] == g.cell and d[203, 100] == 3 * g.cell
    row, col = L.at(np.array([x0]), np.array([y0]))
    assert (row[0], col[0]) == (200, 100)
    outside, _ = L.place(np.array([100.0]), np.array([-10.0]))
    assert not outside.any()


def test_one_floor_for_every_low_value(build):
    assert np.allclose(build.logs(np.array([0, 0.001, 1.0]), 0.01), [-2, -2, 0])
    assert build.floor_of(np.array([0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10.0])) == pytest.approx(3.7)


def test_evidence_groups_stay_out_of_the_greenfield_set():
    from earthmine.training import experiment as ex
    assert not ex.WAMEX & ex.GREEN
    assert not ex.WAMEX & ex.EVERYTHING
