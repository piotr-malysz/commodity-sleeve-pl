"""Writes the outputs of one sample to results/<sample>/."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _jsonable(x):
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (pd.Period, pd.Timestamp)):
        return str(x)
    if hasattr(x, "item"):
        return x.item()
    return x


def write_sample(out: dict, folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for name, obj in out.items():
        if isinstance(obj, pd.DataFrame):
            path = folder / f"{name}.csv"
            obj.to_csv(path, index=False, float_format="%.6g")
        else:
            path = folder / f"{name}.json"
            path.write_text(json.dumps(_jsonable(obj), indent=2) + "\n")
        written.append(path)
    return written
