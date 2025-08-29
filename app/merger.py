from __future__ import annotations
import pandas as pd
from typing import Dict, List, Tuple

def align_and_stack(per_db_frames: Dict[str, pd.DataFrame]) -> Tuple[bool, str, pd.DataFrame]:
    # Find intersection of columns across all frames
    if not per_db_frames:
        return False, "no_frames", pd.DataFrame()
    common_cols = None
    for df in per_db_frames.values():
        cols = set(df.columns.tolist())
        common_cols = cols if common_cols is None else common_cols.intersection(cols)
    if not common_cols:
        return False, "no_common_columns", pd.DataFrame()
    common_cols = list(sorted(common_cols))
    stacks = []
    for db_id, df in per_db_frames.items():
        sub = df[common_cols].copy()
        sub.insert(0, "source_db", db_id)
        stacks.append(sub)
    combined = pd.concat(stacks, axis=0, ignore_index=True)
    return True, "ok", combined
