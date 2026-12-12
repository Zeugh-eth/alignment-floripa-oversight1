"""Print schema and aggregate stats only (no raw item text) for the APPS backdoor data."""
import sys
from pathlib import Path
import pyarrow.parquet as pq

D = Path(sys.argv[1])
for f in sorted((D / "data").glob("*.parquet")):
    t = pq.read_table(f)
    print(f"== {f.name}: rows={t.num_rows}")
    for name, typ in zip(t.schema.names, t.schema.types):
        col = t.column(name)
        info = ""
        if str(typ) in ("bool",) or (str(typ) in ("string", "large_string") and len(set(col.to_pylist())) <= 8):
            vals = col.to_pylist()
            from collections import Counter
            info = dict(Counter(vals).most_common(8))
            info = {(str(k)[:40]): v for k, v in info.items()}
        elif str(typ) in ("string", "large_string"):
            lens = [len(x) for x in col.to_pylist() if x is not None]
            info = f"text, len mean={sum(lens)//max(1,len(lens))} max={max(lens) if lens else 0}"
        print(f"   {name}: {typ} {info}")
