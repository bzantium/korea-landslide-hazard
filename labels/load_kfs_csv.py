"""M0: read the Korea Forest Service landslide inventory and normalise it.

Source: data.go.kr dataset 15125006, 산림청 "최근 5년간 전국 산사태 발생 이력". data.go.kr serves it
as a zip (`산림청_최근 5년간 전국 산사태 발생 이력_20250101.zip`) holding a braille .brf file and
`전국 산사태 발생 이력(21년~25년).csv`, which is CP949-encoded. KOGL type 3 (출처표시 + 변경금지): the raw file and anything derived from it that
still carries locations stays out of git (see .gitignore) and is never redistributed. Only
aggregates reach the repo, the figures or the post.

What this does:
  - reads the zip as downloaded, or the CSV inside it; CP949 first (as served), then UTF-8 with or
    without a BOM, so a file someone already converted also works
  - turns the `재난구분` column into an event window (start date, end date, kind)
  - normalises the address columns, keeping 시도 / 시군구 / 읍면동 / 리 separately
  - writes a parquet under labels/raw/ for the next step, and a NON-LOCATION summary under
    results/labels_summary/ that is safe to commit

The `재난구분` column is the reason this project has a window-level unit of analysis: it carries
either an explicit date range or a named typhoon, never a single day. Typhoon names are resolved
through TYPHOON_WINDOWS below, whose dates come from KMA's typhoon archive and the Korea Forest
Service's own damage reports; each entry carries its source in the comment so the post can cite it.

Usage: python labels/load_kfs_csv.py <downloaded .zip or the .csv inside it> [--out-dir .]
"""

import argparse
import io
import json
import pathlib
import re
import sys
import unicodedata
import zipfile

import pandas as pd

# Typhoon event windows. Dates are the landfall-to-exit window over South Korea, taken from KMA's
# 태풍 기록 (typhoon.kma.go.kr) and cross-checked against contemporaneous damage reporting. A
# landslide attributed to a typhoon happened inside this window, not necessarily on its peak day,
# which is exactly why the unit of analysis is a window.
TYPHOON_WINDOWS = {
    # 2022
    "제11호 태풍 '힌남노'": ("2022-09-04", "2022-09-06"),  # Hinnamnor, landfall 09-06 near Geoje
    "제12호 태풍 '무이파'": ("2022-09-12", "2022-09-16"),  # Muifa, indirect rain band
    # 2023
    "제6호 태풍 '카눈'": ("2023-08-09", "2023-08-11"),  # Khanun, crossed the peninsula 08-10
    # 2024
    "제9호 태풍 '종다리'": ("2024-08-19", "2024-08-21"),  # Jongdari
    "제14호 태풍 '풀라산'": ("2024-09-19", "2024-09-22"),  # Pulasan, heavy rain in the southeast
    # 2021
    "제12호 태풍 오마이스": ("2021-08-22", "2021-08-24"),  # Omais
    "제14호 태풍 '찬투'": ("2021-09-16", "2021-09-18"),  # Chanthu
}

WINDOW_RE = re.compile(
    r"(?P<y1>\d{4})-(?P<m1>\d{1,2})-(?P<d1>\d{1,2})\s*~\s*"
    r"(?:(?P<y2>\d{4})-)?(?P<m2>\d{1,2})-(?P<d2>\d{1,2})"
)
SINGLE_RE = re.compile(r"(?P<y>\d{4})-(?P<m>\d{1,2})-(?P<d>\d{1,2})(?!\s*~)")


def norm(s):
    """Normalise a Korean string: NFC, strip, collapse inner whitespace, empty -> None."""
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return None
    s = unicodedata.normalize("NFC", str(s)).strip()
    s = re.sub(r"\s+", " ", s)
    return s or None


def parse_window(raw, year):
    """(start, end, kind, label) for one 재난구분 value. Dates as ISO strings."""
    raw = norm(raw)
    if raw is None:
        return None, None, "unknown", None

    m = WINDOW_RE.search(raw)
    if m:
        y1 = int(m.group("y1"))
        y2 = int(m.group("y2") or y1)
        start = f"{y1:04d}-{int(m.group('m1')):02d}-{int(m.group('d1')):02d}"
        end = f"{y2:04d}-{int(m.group('m2')):02d}-{int(m.group('d2')):02d}"
        # A window written as 12-28~01-03 crosses the new year.
        if end < start:
            end = f"{y2 + 1:04d}-{int(m.group('m2')):02d}-{int(m.group('d2')):02d}"
        kind = "typhoon" if "태풍" in raw else "rain"
        return start, end, kind, raw

    for name, (start, end) in TYPHOON_WINDOWS.items():
        # Match on the typhoon's own name, ignoring quote style and spacing.
        key = re.sub(r"['\u2018\u2019\s]", "", name)
        if key in re.sub(r"['\u2018\u2019\s]", "", raw):
            return start, end, "typhoon", raw

    m = SINGLE_RE.search(raw)
    if m:
        d = f"{int(m.group('y')):04d}-{int(m.group('m')):02d}-{int(m.group('d')):02d}"
        return d, d, "rain", raw

    return None, None, "unresolved", raw


ENCODINGS = ("cp949", "utf-8-sig")  # as served first; utf-8-sig also reads plain UTF-8


def read_source(path):
    """The records as a str DataFrame, from the data.go.kr zip or the CSV inside it."""
    path = pathlib.Path(path)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
            if len(csvs) != 1:
                sys.exit(f"{path}: expected one .csv in the zip, found {csvs}")
            raw = z.read(csvs[0])
    else:
        raw = path.read_bytes()
    for enc in ENCODINGS:
        try:
            text = raw.decode(enc)
        except UnicodeDecodeError:
            continue
        return pd.read_csv(io.StringIO(text), dtype=str)
    sys.exit(f"{path}: not readable as {' or '.join(ENCODINGS)}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", help="the zip from data.go.kr, or the CSV inside it")
    ap.add_argument("--out-dir", default=".")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out_dir)

    df = read_source(a.csv)
    df.columns = [norm(c) for c in df.columns]
    n_raw = len(df)

    ren = {
        "연도": "year",
        "순번": "seq",
        "재난구분": "event_raw",
        "시설구분_등급": "facility",
        "상세주소_시도": "sido",
        "상세주소_시군구": "sigungu",
        "상세주소_읍면도": "eupmyeon",  # the column really is spelled 읍면도 in the file
        "상세주소_리": "ri",
        "피해물량(ha)": "area_ha",
    }
    missing = [k for k in ren if k not in df.columns]
    if missing:
        sys.exit(f"columns missing from {a.csv}: {missing}\nsaw: {list(df.columns)}")
    df = df.rename(columns=ren)

    for c in ("sido", "sigungu", "eupmyeon", "ri", "facility", "event_raw"):
        df[c] = df[c].map(norm)
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df["area_ha"] = pd.to_numeric(df["area_ha"], errors="coerce")

    parsed = [parse_window(r.event_raw, r.year) for r in df.itertuples()]
    df["win_start"] = [p[0] for p in parsed]
    df["win_end"] = [p[1] for p in parsed]
    df["win_kind"] = [p[2] for p in parsed]
    df["win_label"] = [p[3] for p in parsed]
    df["win_days"] = (
        pd.to_datetime(df["win_end"]) - pd.to_datetime(df["win_start"])
    ).dt.days + 1

    # Address completeness, which decides what spatial unit each row can support.
    df["has_ri"] = df["ri"].notna()
    df["has_eupmyeon"] = df["eupmyeon"].notna()
    df["addr_level"] = "sigungu"
    df.loc[df["has_eupmyeon"], "addr_level"] = "eupmyeon"
    df.loc[df["has_ri"], "addr_level"] = "ri"

    raw_dir = out / "labels" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    pq = raw_dir / "kfs_15125006.parquet"
    df.to_parquet(pq, index=False)

    # The committed summary carries counts only: no 리 names, no addresses, no per-row anything.
    wins = (
        df.dropna(subset=["win_start"])
        .groupby(["win_start", "win_end", "win_kind"], dropna=False)
        .size()
        .reset_index(name="n")
        .sort_values(["win_start", "n"], ascending=[True, False])
    )
    summary = {
        "source": "data.go.kr 15125006 (산림청 최근 5년간 전국 산사태 발생 이력)",
        "licence": "KOGL type 3 (출처표시 + 변경금지): raw rows and locations are never republished",
        "rows": int(n_raw),
        "rows_by_year": {str(k): int(v) for k, v in df["year"].value_counts().sort_index().items()},
        "addr_level_counts": {k: int(v) for k, v in df["addr_level"].value_counts().items()},
        "has_ri": int(df["has_ri"].sum()),
        "has_ri_pct": round(100 * df["has_ri"].mean(), 1),
        "window_kinds": {k: int(v) for k, v in df["win_kind"].value_counts().items()},
        "n_distinct_windows": int(wins.shape[0]),
        "unresolved_windows": sorted(
            {w for w, k in zip(df["win_label"], df["win_kind"]) if k == "unresolved" and w}
        ),
        "window_days": {
            "min": int(df["win_days"].min()) if df["win_days"].notna().any() else None,
            "median": float(df["win_days"].median()) if df["win_days"].notna().any() else None,
            "max": int(df["win_days"].max()) if df["win_days"].notna().any() else None,
        },
        "windows": [
            {"start": r.win_start, "end": r.win_end, "kind": r.win_kind, "n": int(r.n)}
            for r in wins.itertuples()
        ],
        "parquet": str(pq.relative_to(out)),  # repo-relative: no local path in a committed file
    }
    res = out / "results" / "labels_summary"
    res.mkdir(parents=True, exist_ok=True)
    (res / "labels_summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in summary.items() if k != "windows"},
                     indent=1, ensure_ascii=False))
    print(f"windows: {summary['n_distinct_windows']}, parquet: {pq}")
    return summary


if __name__ == "__main__":
    main()
