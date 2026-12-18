"""M0: turn 리-level landslide addresses into 0.1 deg cells, and measure the error that creates.

The Korea Forest Service inventory gives addresses, not coordinates, so a geocoding step sits
between the records and the grid. Two anonymous, openly licensed sources do the work:

  1. OpenStreetMap place nodes whose name ends in 리, fetched once from the Overpass API and cached.
     ODbL 1.0, (c) OpenStreetMap contributors. Point geometry, no polygon.
  2. KOSTAT 2018 읍면동 census boundaries (and 시군구, for disambiguation) as GeoJSON. KOGL type 1
     (출처표시), 통계청 SGIS. Used as the fallback centroid for 리 names OSM does not have, and as
     the source of the error bar, because a polygon has a size and a point does not.

The error is part of the measurement, not a footnote. A 리 node is a village centre, which can sit
a kilometre or two from the slope that actually failed; an 읍면동 centroid has a median equivalent
radius of about 4.4 km. A PARDIG cell is about 9 km across. So every record carries `loc_source`
and `loc_err_km`, the acceptance test reports their distribution, and the post states it.

Note on ODbL: joining OSM coordinates onto the label table produces a derived database. We never
publish it (KOGL type 3 forbids republishing the labels anyway), so the share-alike obligation never
triggers; only aggregate counts leave this machine.

Usage:
  python labels/geocode_ri.py --labels labels/raw/kfs_15125006.parquet [--refresh]
"""

import argparse
import json
import pathlib
import re
import time
import unicodedata
import urllib.request

import numpy as np
import pandas as pd

OVERPASS = "https://overpass-api.de/api/interpreter"
# A User-Agent is mandatory (the default curl UA gets HTTP 406) and it must contain no parentheses,
# which also gets 406. Keep it plain and generic.
UA = "landslide-geocode-script/1.0"
# Both sources are pinned, so a fetch from an empty cache gets the data the committed labels came
# from: Overpass answers as of the OSM snapshot the owner's run saw (timestamp_osm_base), and the
# KOSTAT files come from a fixed southkorea-maps commit (sha256 checked after the fetch).
OSM_DATE = "2026-12-17T08:02:43Z"
OVERPASS_Q = (f'[out:json][timeout:550][date:"{OSM_DATE}"];'
              'node["place"]["name"~"리$"](33.0,124.5,38.65,131.1);out body;')
KOSTAT_SHA = "fe65e05e549d04083e52f380a7e9166a8ea0a01e"
KOSTAT_EMD = (f"https://raw.githubusercontent.com/southkorea/southkorea-maps/{KOSTAT_SHA}/"
              "kostat/2018/json/skorea-submunicipalities-2018-geo.json")
KOSTAT_SGG = (f"https://raw.githubusercontent.com/southkorea/southkorea-maps/{KOSTAT_SHA}/"
              "kostat/2018/json/skorea-municipalities-2018-geo.json")
KOSTAT_SHA256 = {
    "kostat_emd_2018.geojson": "4debfe9998050a718f63e8b69647d8b04e344bbb6feeec2dd6ff1f34c0646c53",
    "kostat_sgg_2018.geojson": "14c174c880d45c3c62aa97d9d4fc0d8605f0999560a4b70096567a8eb77f2ca9",
}
CACHE = pathlib.Path("labels/raw/geocode_cache")
CELL = 0.1
# Fallback position error for a 리 whose 읍면동 polygon is missing: the national median
# equivalent radius of a 법정리. It is a modelled village radius, not a measured displacement of
# the failed slope; a PARDIG cell is about 9 km across for comparison.
RI_NOMINAL_ERR_KM = 1.34
# Korea box, matching the feature grid.
LAT0, LAT1, LON0, LON1 = 33.0, 38.7, 125.5, 129.8


def nfc(s):
    return unicodedata.normalize("NFC", str(s)).strip() if s is not None else None


def sgg_keys(sido, sigungu):
    """Candidate 시군구 keys for one record.

    Two normalisations here are worth real coverage, not cosmetic. KOSTAT writes 시군구 names with
    no space (포항시남구, 창원시진해구) while the inventory writes "포항시 북구" or just "포항시", so
    spaces are stripped. And a 구 inside a 시 is indexed under the parent 시 too, because the
    inventory often stops at the 시 while OSM nodes and KOSTAT polygons sit in the 구. Skipping
    either one costs several points of match rate.

    The join never uses 시도. The 법정동코드 table is already on the 전남광주통합특별시 merger, so
    matching on 시도 drops about a fifth of these rows; matching from 시군구 downward does not.
    """
    out = set()
    if sigungu:
        s = nfc(sigungu)
        nospace = re.sub(r"\s+", "", s)
        out |= {s, nospace}
        m = re.match(r"(.+?[시군])(?:\s*(.+구))?$", s)
        if m:
            out.add(m.group(1))                      # 포항시 북구 -> 포항시
            if m.group(2):
                out.add(re.sub(r"\s+", "", m.group(1) + m.group(2)))   # -> 포항시북구
    return {x for x in out if x}


def owner_aliases(owner):
    """The forms a KOSTAT 시군구 name should be findable under: itself, and its parent 시."""
    if not owner:
        return ()
    o = nfc(owner)
    out = {o, re.sub(r"\s+", "", o)}
    m = re.match(r"(.+?[시군])(.+구)$", re.sub(r"\s+", "", o))
    if m:
        out.add(m.group(1))
    return tuple(out)


def fetch(url, dest, data=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return dest, False
    req = urllib.request.Request(
        url, data=data.encode() if data else None, headers={"User-Agent": UA})
    last = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                dest.write_bytes(r.read())
            return dest, True
        except Exception as e:  # Overpass answers 502 "at capacity" under load
            last = e
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"could not fetch {url}: {last}")


def ring_centroid_and_extent(coords):
    """Area-weighted centroid and an equivalent radius in km for a polygon ring list."""
    from shapely.geometry import shape
    g = shape(coords)
    c = g.representative_point() if not g.is_valid else g.centroid
    lat = float(c.y)
    # Degrees to km at this latitude.
    km2 = abs(g.area) * (111.32 * np.cos(np.radians(lat))) * 110.54
    return float(c.x), lat, float(np.sqrt(max(km2, 0.0) / np.pi))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default="labels/raw/kfs_15125006.parquet")
    ap.add_argument("--out", default="labels/raw/positives.parquet")
    ap.add_argument("--acceptance", default="results/labels_summary/geocode_summary.json",
                    help="the gate itself lives in labels/check_labels.py; this is "
                         "just what the geocoder saw")
    a = ap.parse_args(argv)

    df = pd.read_parquet(a.labels)
    for c in ("sido", "sigungu", "eupmyeon", "ri"):
        df[c] = df[c].map(nfc)

    # ---- sources -----------------------------------------------------------------
    p_osm, got_osm = fetch(OVERPASS, CACHE / "osm_ri_nodes.json", data=f"data={OVERPASS_Q}")
    p_emd, got_emd = fetch(KOSTAT_EMD, CACHE / "kostat_emd_2018.geojson")
    p_sgg, got_sgg = fetch(KOSTAT_SGG, CACHE / "kostat_sgg_2018.geojson")
    import hashlib
    for pth in (p_emd, p_sgg):
        got = hashlib.sha256(pth.read_bytes()).hexdigest()
        if got != KOSTAT_SHA256[pth.name]:
            raise SystemExit(f"{pth} sha256 {got} differs from the pinned file; delete it and rerun")
    print(f"sources: osm {p_osm.stat().st_size/1e6:.1f} MB (fetched={got_osm}), "
          f"emd {p_emd.stat().st_size/1e6:.1f} MB, sgg {p_sgg.stat().st_size/1e6:.1f} MB",
          flush=True)

    osm = json.loads(p_osm.read_text())
    sgg = json.loads(p_sgg.read_text())
    emd = json.loads(p_emd.read_text())

    from shapely.geometry import shape, Point
    from shapely.strtree import STRtree

    sgg_geoms, sgg_names = [], []
    for f in sgg["features"]:
        sgg_geoms.append(shape(f["geometry"]))
        sgg_names.append(nfc(f["properties"].get("name")))
    sgg_tree = STRtree(sgg_geoms)

    # 리 nodes keyed by (시군구 as found by point-in-polygon, 리 name)
    ri_index = {}
    outside = 0
    for el in osm["elements"]:
        nm = nfc((el.get("tags") or {}).get("name"))
        if not nm or not nm.endswith("리"):
            continue
        pt = Point(el["lon"], el["lat"])
        hits = sgg_tree.query(pt)
        owner = None
        for h in np.atleast_1d(hits):
            if sgg_geoms[int(h)].covers(pt):
                owner = sgg_names[int(h)]
                break
        if owner is None:
            outside += 1   # the bbox reaches into DPRK territory
            continue
        for key in owner_aliases(owner):
            ri_index.setdefault((key, nm), []).append((el["lon"], el["lat"]))

    # 읍면동 centroids keyed by (시군구, 읍면동)
    emd_index = {}
    for f in emd["features"]:
        nm = nfc(f["properties"].get("name"))
        code = str(f["properties"].get("code", ""))
        lon, lat, rkm = ring_centroid_and_extent(f["geometry"])
        pt = Point(lon, lat)
        owner = None
        for h in np.atleast_1d(sgg_tree.query(pt)):
            if sgg_geoms[int(h)].covers(pt):
                owner = sgg_names[int(h)]
                break
        for key in owner_aliases(owner):
            emd_index.setdefault((key, nm), []).append((lon, lat, rkm, code))

    # ---- match -------------------------------------------------------------------
    # Build name -> [(owner, points)] views once, so each row is a dict lookup and the owner
    # comparison is a cheap prefix test rather than a scan over every key.
    ri_by_name = {}
    for (owner, nm), pts in ri_index.items():
        ri_by_name.setdefault(nm, []).append((owner, pts))
    emd_by_name = {}
    for (owner, nm), vals in emd_index.items():
        emd_by_name.setdefault(nm, []).append((owner, vals))

    # How many 리 nodes fall inside each 읍면동 polygon, for the per-record error estimate.
    ri_count_in_emd = {}
    emd_shapes = []
    for f in emd["features"]:
        emd_shapes.append((nfc(f["properties"].get("name")), shape(f["geometry"])))
    emd_tree = STRtree([g for _, g in emd_shapes])
    for (owner, nm), pts in list(ri_index.items()):
        for lon, lat in pts:
            pt = Point(lon, lat)
            for h in np.atleast_1d(emd_tree.query(pt)):
                e_nm, e_geom = emd_shapes[int(h)]
                if e_geom.covers(pt):
                    for key in owner_aliases(owner):
                        k = (key, e_nm)
                        ri_count_in_emd[k] = ri_count_in_emd.get(k, 0) + 1
                    break

    def owner_matches(owner, keys):
        if not owner:
            return False
        return any(owner.startswith(k) or k.startswith(owner) for k in keys)

    def best_match(cands, keys):
        """The most specific candidate whose owner matches the record, or None.

        A name can match under several owners: the 구 itself and its parent 시, whose alias
        pools every same-name node in the city. Taking the first match made the result depend
        on set iteration order, which changes with PYTHONHASHSEED from run to run (review D5).
        An owner equal to one of the record's keys wins over a prefix match, a longer owner
        over a shorter one, and the name breaks any remaining tie.
        """
        hits = [(owner in keys, len(owner), owner, vals)
                for owner, vals in cands if owner_matches(owner, keys)]
        if not hits:
            return None
        best = max(hits, key=lambda h: (h[0], h[1], h[2]))
        return best[2], best[3]

    def place(r):
        """(lon, lat, source, err_km) for one row, or NaNs if nothing matched."""
        keys = sgg_keys(r.sido, r.sigungu)
        # The inventory often writes a city's 구 in the 읍면도 column (청주시 / 상당구 / 신대리);
        # use it as a 시군구 key too, so the 리 is looked up in that 구 and not city-wide.
        if r.eupmyeon and r.eupmyeon.endswith("구") and r.sigungu:
            keys = keys | {re.sub(r"\s+", "", nfc(r.sigungu) + r.eupmyeon)}
        if r.ri:
            m = best_match(ri_by_name.get(r.ri, []), keys)
            if m is not None:
                owner, pts = m
                lon = float(np.mean([p[0] for p in pts]))
                lat = float(np.mean([p[1] for p in pts]))
                # Error estimate, per record rather than a flat constant: a 리 occupies roughly
                # its 읍면동's area divided by the number of 리 in it, so its equivalent radius
                # is the 읍면동's divided by the square root of that count. Where the 읍면동
                # polygon is missing, fall back to the measured national median.
                err = RI_NOMINAL_ERR_KM
                e = best_match(emd_by_name.get(r.eupmyeon, []), keys) if r.eupmyeon else None
                if e is not None:
                    e_owner, vals = e
                    n_ri = max(1, ri_count_in_emd.get((e_owner, r.eupmyeon), 1))
                    err = float(np.mean([v[2] for v in vals]) / np.sqrt(n_ri))
                if len(pts) > 1:
                    # Duplicate nodes with the same name put a floor under the error.
                    dlon = (max(p[0] for p in pts) - min(p[0] for p in pts)) * 88.0
                    dlat = (max(p[1] for p in pts) - min(p[1] for p in pts)) * 110.54
                    err = float(max(err, np.hypot(dlon, dlat) / 2))
                return lon, lat, "osm_ri", err
        e = best_match(emd_by_name.get(r.eupmyeon, []), keys) if r.eupmyeon else None
        if e is not None:
            _, vals = e
            lon = float(np.mean([v[0] for v in vals]))
            lat = float(np.mean([v[1] for v in vals]))
            return lon, lat, "kostat_emd", float(np.mean([v[2] for v in vals]))
        return np.nan, np.nan, "unmatched", np.nan

    placed = [place(r) for r in df.itertuples()]
    assert len(placed) == len(df), "one result per row or the join is wrong"
    df["lon_pt"] = [p[0] for p in placed]
    df["lat_pt"] = [p[1] for p in placed]
    df["loc_source"] = [p[2] for p in placed]
    df["loc_err_km"] = [p[3] for p in placed]

    inbox = (df["lat_pt"].between(LAT0, LAT1)) & (df["lon_pt"].between(LON0, LON1))
    df["in_box"] = inbox.fillna(False)
    df["cell_lat"] = np.round(np.round(df["lat_pt"] / CELL) * CELL, 1)
    df["cell_lon"] = np.round(np.round(df["lon_pt"] / CELL) * CELL, 1)

    good = df[df["in_box"] & df["loc_source"].ne("unmatched")]
    pos = (good.groupby(["win_start", "win_end", "cell_lat", "cell_lon"])
               .agg(n=("seq", "size"), err_km=("loc_err_km", "mean"),
                    src=("loc_source", lambda s: s.mode().iat[0]))
               .reset_index()
               .rename(columns={"cell_lat": "lat", "cell_lon": "lon"}))
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pos.to_parquet(out, index=False)
    df.to_parquet(out.with_name("kfs_geocoded.parquet"), index=False)

    acc = {
        "rows": int(len(df)),
        "matched": int((df["loc_source"] != "unmatched").sum()),
        "matched_pct": round(100 * float((df["loc_source"] != "unmatched").mean()), 1),
        "by_source": {k: int(v) for k, v in df["loc_source"].value_counts().items()},
        "in_box": int(df["in_box"].sum()),
        "osm_nodes_total": int(len(osm["elements"])),
        "osm_nodes_outside_kr": int(outside),
        "loc_err_km": {
            "median": round(float(df["loc_err_km"].median()), 2),
            "p90": round(float(df["loc_err_km"].quantile(0.9)), 2),
            "max": round(float(df["loc_err_km"].max()), 2),
        },
        "distinct_positive_cells": int(pos.groupby(["lat", "lon"]).ngroups),
        "distinct_cell_windows": int(len(pos)),
        "windows_with_a_positive": int(pos["win_start"].nunique()),
        "landslides_placed": int(pos["n"].sum()),
        "cell_window_landslide_counts": {
            "median": float(pos["n"].median()), "max": int(pos["n"].max()),
        },
        "sources": {
            "osm": {"url": OVERPASS, "query": OVERPASS_Q, "snapshot": OSM_DATE,
                    "licence": "ODbL 1.0",
                    "attribution": "(c) OpenStreetMap contributors, "
                                   "https://www.openstreetmap.org/copyright"},
            "kostat": {"url": KOSTAT_EMD, "url_sgg": KOSTAT_SGG, "commit": KOSTAT_SHA,
                       "sha256": KOSTAT_SHA256, "licence": "KOGL type 1 (출처표시)",
                       "attribution": "통계청 통계지리정보서비스 SGIS 센서스용 행정구역경계 2018, "
                                      "공공누리 제1유형"},
        },
        "note": ("geocoding error is reported, not hidden: an osm_ri record gets its 읍면동 "
                 "polygon radius divided by the square root of the number of 리 in it, a "
                 "kostat_emd record gets the 읍면동 radius itself. A PARDIG cell is about 9 km "
                 "across."),
    }
    pathlib.Path(a.acceptance).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.acceptance).write_text(
        json.dumps(acc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(acc, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
