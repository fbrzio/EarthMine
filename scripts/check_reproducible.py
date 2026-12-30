"""Rebuild the feature table in a scratch folder from raw files and compare its hash with the recorded one."""
import hashlib
import json
import tempfile
from pathlib import Path

import pandas as pd

from earthmine import config
from earthmine.features import build as fb
from earthmine.preprocessing import build_tables as bt
from earthmine.training import labels

want = json.loads((config.METADATA / "feature_schema_500.json").read_text())["content_sha256"]
with tempfile.TemporaryDirectory() as t:
    for m in (config,):
        m.PROCESSED = Path(t) / "processed"
        m.REPORTS = Path(t) / "reports"
    bt.build()
    df, _ = fb.build(500)
    df = labels.attach(df, fb.grid_from_config(500))
    got = hashlib.sha256(pd.util.hash_pandas_object(df, index=False).to_numpy().tobytes()).hexdigest()
print("recorded", want[:16], "rebuilt", got[:16], "MATCH" if got == want else "DIFFERENT")
raise SystemExit(got != want)
