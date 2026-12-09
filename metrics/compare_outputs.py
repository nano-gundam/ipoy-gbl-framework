"""Check that a rerun reproduces a committed output table.

    python -m metrics.compare_outputs OLD.csv NEW.csv [--new-columns reason]

Same rows and columns, text equal, numbers equal within 1e-9 (two computers can round a line
fit differently in the last digits). ``--new-columns`` names columns NEW may add.
Exit code 0 if they match, 1 with the differences listed if not.
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

TOLERANCE = 1e-9


def differences(old: pd.DataFrame, new: pd.DataFrame, new_columns: list[str] = ()) -> list[str]:
    out = []
    added = [c for c in new.columns if c not in old.columns]
    if sorted(added) != sorted(new_columns):
        out.append(f"added columns {added}, expected {list(new_columns)}")
    new = new.drop(columns=[c for c in added if c in new_columns])
    if list(old.columns) != list(new.columns):
        return out + [f"columns differ: {list(old.columns)} vs {list(new.columns)}"]
    if len(old) != len(new):
        return out + [f"rows differ: {len(old)} vs {len(new)}"]
    for c in old.columns:
        a, b = old[c], new[c]
        if a.dtype.kind in "fi" and b.dtype.kind in "fi":
            same = np.isclose(a, b, rtol=0, atol=TOLERANCE, equal_nan=True)
        else:
            same = ((a.astype(str) == b.astype(str)) | (a.isna() & b.isna())).to_numpy()
        if not same.all():
            out.append(f"column {c}: {int((~same).sum())} rows differ, first at row {int(np.argmin(same))}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--new-columns", nargs="*", default=[])
    a = ap.parse_args(argv)
    diff = differences(pd.read_csv(a.old), pd.read_csv(a.new), a.new_columns)
    print("\n".join(diff) if diff else f"match: {a.new}")
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main())
