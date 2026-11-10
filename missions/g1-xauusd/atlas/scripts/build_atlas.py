"""Assemble ATLAS.md from ATLAS_template.md by inlining tables.

Placeholder syntax (one per line):
    {{table:NAME}}                                   whole table with its caption (tables/NAME.md)
    {{table:NAME::cols=a;b;c}}                       selected columns
    {{table:NAME::query=<pandas query>}}             selected rows (column names with spaces in backticks)
    {{table:NAME::cols=a;b::query=...::head=12}}     combinations
The narrative numbers in the template were written from these same tables; rerun this script after run_all.sh.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

import common as C

ATLAS = Path(__file__).resolve().parents[1]
tpl = (ATLAS / "ATLAS_template.md").read_text()


def caption_of(name: str) -> str:
    lines = (C.TABLES / f"{name}.md").read_text().splitlines()
    out = []
    for ln in lines:
        if ln.startswith("|"):
            break
        out.append(ln)
    return "\n".join(out).strip()


def render(spec: str) -> str:
    parts = spec.split("::")
    name = parts[0]
    opts = dict(p.split("=", 1) for p in parts[1:])
    if not (C.TABLES / f"{name}.csv").exists():
        return (C.TABLES / f"{name}.md").read_text()
    df = pd.read_csv(C.TABLES / f"{name}.csv")
    if "query" in opts:
        df = df.query(opts["query"])
    if "cols" in opts:
        df = df[opts["cols"].split(";")]
    if "head" in opts:
        df = df.head(int(opts["head"]))
    cap = caption_of(name)
    return (cap + "\n\n" if cap else "") + C.to_md(df) + "\n"


def sub(m):
    return render(m.group(1).strip())


out = re.sub(r"\{\{table:(.*?)\}\}", sub, tpl)
(ATLAS / "ATLAS.md").write_text(out)
print(f"ATLAS.md written ({len(out):,} characters)")
