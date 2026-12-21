"""Download, verify and load the experiment into DuckDB."""
import hashlib
import urllib.request

import duckdb
import numpy as np
import pandas as pd

from . import config as c


def download(path=c.RAW_CSV):
    """Fetch the file from its publisher if missing, then check its SHA-256."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(c.SOURCE_URL, timeout=120) as r:
            path.write_bytes(r.read())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != c.SOURCE_SHA256:
        raise ValueError(f"{path.name} does not match the expected checksum: {digest}")
    return path


def split_half(arm, seed=c.SEED):
    """Assign 'A' or 'B' at random, 50/50 within each arm."""
    arm = np.asarray(arm)
    rng = np.random.default_rng(seed)
    half = np.full(len(arm), "B", dtype=object)
    for a in sorted(set(arm)):
        idx = np.flatnonzero(arm == a)
        half[rng.permutation(idx)[: len(idx) // 2]] = "A"
    return half


def prepare(raw):
    """Add readable analysis columns. Nothing is dropped."""
    df = raw.copy()
    df.insert(0, "customer_id", np.arange(1, len(df) + 1))  # row number: the file has no ID
    df["arm"] = df["segment"].map(
        {"Mens E-Mail": "mens", "Womens E-Mail": "womens", "No E-Mail": "none"}
    )
    df["affinity"] = np.select(
        [(df.mens == 1) & (df.womens == 1), df.mens == 1, df.womens == 1],
        ["both", "mens_only", "womens_only"], default="neither",
    )
    df["recency_band"] = np.where(df.recency <= 6, "1-6 months", "7-12 months")
    df["history_band"] = np.where(df.history >= df.history.median(), "At or above median", "Below median")
    df["customer_type"] = np.where(df.newbie == 1, "New", "Established")
    df["half"] = split_half(df["arm"])
    return df


def load():
    return prepare(pd.read_csv(download()))


def connect(df):
    """In-memory DuckDB with the prepared table registered as `customers`."""
    con = duckdb.connect()
    con.register("customers_df", df)
    con.execute("CREATE TABLE customers AS SELECT * FROM customers_df")
    return con


def run_sql(con, name, **params):
    """Run every statement in sql/<name>; return one DataFrame per `-- name:` block."""
    out = {}
    for block in (c.SQL_DIR / name).read_text(encoding="utf-8").split("-- name:")[1:]:
        label, sql = block.split("\n", 1)
        used = {k: v for k, v in params.items() if f"${k}" in sql}
        out[label.strip()] = con.execute(sql, used).df() if used else con.execute(sql).df()
    return out
