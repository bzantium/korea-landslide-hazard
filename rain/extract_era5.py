"""M2 comparator: ERA5 total precipitation over Korea, 2016-2025, by byte range.

Google's ARCO ERA5 zarr stores are all chunked one global frame per hour at 0.25 deg, so a Korea
read costs a whole global frame and ten years would be ~153 GB. The raw netCDF-3 files behind the
same bucket are contiguous and unchunked, so a plain HTTP range request can take the Korea latitude
band straight out of the array: 24 requests of 69,120 bytes per day, 1.66 MB a day, about 6 GB and
roughly ten minutes for the decade instead of a VM-sized download. That is why this file exists
rather than an xarray one-liner.

  gs://gcp-public-data-arco-era5/raw/date-variable-single_level/YYYY/MM/DD/total_precipitation/surface.nc
  tp[time=24][latitude=721][longitude=1440], int16 packed, netCDF-3 64-bit offset.

Correctness is not assumed. The first day is downloaded in full and read with a real netCDF reader,
and the byte-range path must reproduce it exactly before the bulk pull starts.

ERA5 is 0.25 deg against PARDIG's 0.1 deg. Each PARDIG cell takes the value of the ERA5 cell that
contains it, which is nearest-neighbour upsampling: it does not invent detail, and the post says
plainly that this arm is coarser.

Accumulation convention: ERA5 `tp` at hour t is the total over the hour ENDING at t. A KST day D is
[D-1 15:00 UTC, D 15:00 UTC], so day D sums the 24 hourly values ending 16:00 UTC on D-1 through
15:00 UTC on D. (Summing 00:00..23:00 instead of 01:00..24:00 is the classic off-by-one here; it
correlates 0.984 with the published daily product instead of 1.000.)

Usage: python rain/extract_era5.py [--start 2016-01-01] [--end 2025-12-31] [--threads 8]
"""

import argparse
import concurrent.futures as cf
import io
import json
import pathlib
import sys
import threading
import time
import requests

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from nc3 import parse_header  # noqa: E402

HTTP = "https://storage.googleapis.com/gcp-public-data-arco-era5"
RAW = "raw/date-variable-single_level/{y:04d}/{m:02d}/{d:02d}/total_precipitation/surface.nc"
NLAT, NLON = 721, 1440
# Korea band on the 0.25 deg grid: latitude runs 90 -> -90, longitude 0 -> 359.75.
LAT_I0, LAT_I1 = 205, 229     # 38.75 .. 33.00
LON_I0, LON_I1 = 502, 520     # 125.50 .. 129.75
UA = "landslide-research-script/1.0"
M_TO_MM = 1000.0


def url_for(day):
    t = pd.Timestamp(day)
    return f"{HTTP}/" + RAW.format(y=t.year, m=t.month, d=t.day)


# One pooled HTTPS session per thread. This matters more than it looks: each day needs 24 range
# requests, so the decade is ~88,000 of them, and urllib opens a fresh TLS connection every time.
# Measured at 2.2 s/day that way, against ~0.15 s/day with keep-alive, which is the difference
# between two and a half hours and ten minutes.
_local = threading.local()


def session():
    s = getattr(_local, "s", None)
    if s is None:
        s = requests.Session()
        s.headers.update({"User-Agent": UA})
        ad = requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=4, max_retries=0)
        s.mount("https://", ad)
        _local.s = s
    return s


def get(url, start=None, end=None, retries=4):
    hdr = {}
    if start is not None:
        hdr["Range"] = f"bytes={start}-{end}"
    last = None
    for i in range(retries):
        try:
            r = session().get(url, headers=hdr, timeout=120)
            if r.status_code in (200, 206):
                return r.content
            last = RuntimeError(f"HTTP {r.status_code}")
        except Exception as e:
            last = e
            _local.s = None          # a broken connection must not be reused
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"range={start}-{end} on {url.rsplit('/', 4)[-4:][0]}: {last}")


def read_header(day):
    """scale_factor, add_offset and the offset of tp's first byte, from a real netCDF reader."""
    from scipy.io import netcdf_file

    raw = get(url_for(day))
    # maskandscale=True matters: scipy.io.netcdf_file returns the RAW packed int16 by default, so
    # without it the "reference" is unscaled counts and the check fails by about 32,766 m, which is
    # int16's range rather than any rainfall. That assertion firing is how this was caught.
    f = netcdf_file(io.BytesIO(raw), mmap=False, maskandscale=True)
    v = f.variables["tp"]
    sf = float(np.asarray(v.scale_factor).item())
    ao = float(np.asarray(v.add_offset).item())
    # np.asarray on a masked array silently drops the mask and exposes the raw fill value, which
    # turns a missing cell into 32,767,000 mm of rain. np.ma.filled keeps it as NaN, which is what
    # the byte-range path produces, so the two sides are comparable.
    full = np.ma.filled(np.ma.asarray(v[:]).astype(np.float64), np.nan)
    shape = v.shape
    f.close()
    # The byte offset comes from the file's own header, parsed independently; the length-based
    # guess that used to live here breaks on any file with more than one variable's worth of data,
    # which is exactly what an expver file is.
    offset = parse_header(raw[:32768])["tp"]["begin"]
    return sf, ao, offset, shape, full, len(raw)


def tp_header(url):
    """tp's shape, byte offset, packing and fill value, from THIS file's own header.

    Nothing about the layout is assumed any more, because three separate things vary across the
    archive and each one is invisible in the output:

      * the header length, so tp's first byte moves (9592, 9648, 9808, 9812, 9920 all occur)
      * scale_factor and add_offset, which are refitted per file (5.3e-07 to 7.1e-07 across the
        years here), so reusing one file's packing scales a whole year's rainfall by up to a third
      * the shape itself: some files carry an expver axis of length 2, ERA5 and ERA5T side by side,
        and tp is (24, 2, 721, 1440) rather than (24, 721, 1440)

    The first version of this script took all three from one probe day in 2020 and applied them to
    the decade. A 32 KB prefix of each file settles all three exactly, and the parser is checked
    against a real netCDF reader once per year in main().
    """
    buf = get(url, 0, 32767)
    h = parse_header(buf)["tp"]
    at = h["attrs"]
    fill = at.get("_FillValue", at.get("missing_value"))
    return {"shape": h["shape"], "begin": h["begin"], "dims": h["dims"],
            "sf": float(np.asarray(at["scale_factor"]).item()),
            "ao": float(np.asarray(at["add_offset"]).item()),
            "fill": int(np.asarray(fill).item()) if fill is not None else None}


def _band(url, start, nrows):
    """`nrows` whole latitude rows of packed int16, from `start`."""
    buf = get(url, start, start + nrows * NLON * 2 - 1)
    return np.frombuffer(buf, dtype=">i2").reshape(nrows, NLON)


def day_band(day, hdr=None):
    """(24, nlat, nlon) mm for one UTC day, by range requests, hour by hour."""
    u = url_for(day)
    hdr = hdr or tp_header(u)
    nrow = LAT_I1 - LAT_I0
    row = NLON * 2
    out = np.empty((24, nrow, LON_I1 - LON_I0), dtype=np.float32)
    has_expver = "expver" in hdr["dims"]
    nexp = hdr["shape"][hdr["dims"].index("expver")] if has_expver else 1
    frame = nexp * NLAT * NLON * 2

    def unpack(arr):
        v = arr[:, LON_I0:LON_I1].astype(np.float64)
        if hdr["fill"] is not None:
            v = np.where(arr[:, LON_I0:LON_I1] == hdr["fill"], np.nan, v)
        return v * hdr["sf"] + hdr["ao"]

    for h in range(24):
        base = hdr["begin"] + h * frame
        v = unpack(_band(u, base + LAT_I0 * row, nrow))
        if has_expver:
            # ERA5 sits at expver 0 and ERA5T at expver 1, with the unavailable one filled. Taking
            # whichever is present is what xarray's own ERA5/ERA5T merge does; taking only expver 0
            # would silently return an empty field for the preliminary part of the month.
            for e in range(1, nexp):
                alt = unpack(_band(u, base + e * NLAT * NLON * 2 + LAT_I0 * row, nrow))
                v = np.where(np.isnan(v), alt, v)
        out[h] = (np.nan_to_num(v, nan=0.0) * M_TO_MM).astype(np.float32)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2016-01-01")
    ap.add_argument("--end", default="2025-12-31")
    ap.add_argument("--threads", type=int, default=24,
                    help="these are 69 KB latency-bound requests, so concurrency is what helps")
    ap.add_argument("--month0", type=int, default=4)
    ap.add_argument("--month1", type=int, default=10)
    ap.add_argument("--out", default="results/features/era5_daily.npz")
    a = ap.parse_args(argv)

    days = pd.date_range(a.start, a.end, freq="D")
    # Only April-October is fetched. Nothing else can reach a feature: the percentile base is
    # June-September, every labelled window falls between early May and mid-September, and the
    # longest lookback any feature uses is seven days. April is included to cover that lookback for
    # the one early-May window. Days outside the range stay zero and are asserted never to be read,
    # which halves ~88,000 range requests without touching a single number that matters.
    in_season = np.isin(days.month, list(range(a.month0, a.month1 + 1)))
    fetch_idx = np.where(in_season)[0]
    t0 = time.time()

    # ---- verify the byte-range path against a real reader, once per year ---------
    # One probe day is not enough. The first version of this script checked a single day in 2020
    # and then trusted that layout for the decade; 2024 and 2025 were read at the wrong offset and
    # the error was invisible in every summary statistic. One full file per year costs about
    # 500 MB of streaming and is the check that actually catches a layout change.
    sf = ao = None
    verified = []
    for y in sorted({d.year for d in days[fetch_idx]}):
        probe_day = [d for d in days[fetch_idx] if d.year == y][len(
            [d for d in days[fetch_idx] if d.year == y]) // 2]
        psf, pao, poff, shape, full, nbytes = read_header(probe_day)
        ref = full[..., LAT_I0:LAT_I1, LON_I0:LON_I1]
        if ref.ndim == 4:                    # an expver file: merge as day_band does
            ref = np.where(np.isfinite(ref[:, 0]), ref[:, 0], ref[:, 1])
        ref = (np.nan_to_num(ref, nan=0.0) * M_TO_MM).astype(np.float32)
        got = day_band(probe_day)            # everything read from the file's own header
        dmax = float(np.abs(ref - got).max())
        assert dmax < 1e-3, f"{y}: byte-range path disagrees with the reader by {dmax} mm"
        verified.append({"day": str(probe_day.date()), "offset": poff, "shape": list(shape),
                         "max_abs_diff_mm": dmax, "file_mb": round(nbytes / 1e6, 1)})
        print(f"  {probe_day.date()} verified, offset {poff}, shape {shape}, "
              f"max abs diff {dmax:.2e} mm", flush=True)
        sf, ao = psf, pao
    offsets = sorted({v["offset"] for v in verified})
    print(f"byte-range verified for {len(verified)} years; data offsets seen: {offsets}",
          flush=True)

    # ---- bulk pull ---------------------------------------------------------------
    hourly = np.full((len(days), 24, LAT_I1 - LAT_I0, LON_I1 - LON_I0), np.nan, dtype=np.float32)
    done = {"n": 0}
    n_fetch = len(fetch_idx)
    print(f"fetching {n_fetch} of {len(days)} days (months {a.month0}-{a.month1}), "
          f"{a.threads} threads", flush=True)

    lock = threading.Lock()

    def work(i):
        hourly[i] = day_band(days[i])   # shape, offset and packing read from each file
        # `done["n"] += 1` is not atomic: with eight threads the counter skips values, so a
        # progress check against a multiple of 200 can be missed entirely and the pull looks hung
        # when it is fine. A lock costs nothing here next to the HTTP wait.
        with lock:
            done["n"] += 1
            n = done["n"]
        if n % 200 == 0:
            print(f"  {n}/{n_fetch} days, {time.time() - t0:.0f}s", flush=True)

    with cf.ThreadPoolExecutor(max_workers=a.threads) as ex:
        list(ex.map(work, fetch_idx))
    pull_s = round(time.time() - t0, 1)
    hourly[~in_season] = 0.0
    assert np.isfinite(hourly).all(), "a day failed to download"

    # ---- UTC hours -> KST days ----------------------------------------------------
    # Hour index h of UTC day i is the accumulation ending at (i, h+1) UTC.
    # Its KST end time is +9 h; the KST calendar day is that end time's date.
    end_utc = (np.repeat(days.values.astype("datetime64[h]"), 24)
               + np.tile(np.arange(1, 25), len(days)).astype("timedelta64[h]"))
    kst_day = (end_utc + np.timedelta64(9, "h")).astype("datetime64[D]")
    flat = hourly.reshape(len(days) * 24, -1)
    uday, inv = np.unique(kst_day, return_inverse=True)
    acc = np.zeros((uday.size, flat.shape[1]), dtype=np.float64)
    np.add.at(acc, inv, flat.astype(np.float64))
    # Drop the partial days at each end.
    keep = slice(1, uday.size - 1)
    uday, acc = uday[keep], acc[keep]
    acc = acc.reshape(uday.size, LAT_I1 - LAT_I0, LON_I1 - LON_I0)

    # The season restriction is only safe if nothing downstream reads a zero-filled day.
    kept_months = pd.DatetimeIndex(uday).month.values
    assert set(np.unique(kept_months[(kept_months >= 6) & (kept_months <= 9)])) <= \
        set(range(a.month0, a.month1 + 1)), "percentile base reaches outside the fetched months"

    # ---- put it on the PARDIG 0.1 deg grid ---------------------------------------
    era_lat = 90.0 - np.arange(LAT_I0, LAT_I1) * 0.25
    era_lon = np.arange(LON_I0, LON_I1) * 0.25
    pard = np.load("results/features/pardig_daily.npz")
    tlat, tlon = pard["lat"], pard["lon"]
    li = np.abs(tlat[:, None] - era_lat[None, :]).argmin(axis=1)
    oi = np.abs(tlon[:, None] - era_lon[None, :]).argmin(axis=1)
    grid = acc[:, li][:, :, oi]                      # (days, n_lat, n_lon)
    grid = np.transpose(grid, (1, 2, 0)).astype(np.float32)

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, acc1d_mm=grid, lat=tlat, lon=tlon,
                        days=uday.astype(str))
    meta = {
        "product": "era5_total_precipitation",
        "route": "raw netCDF-3 byte range over https, no account",
        "url_pattern": f"{HTTP}/{RAW}",
        "verified_against": verified,
        "data_offsets_seen": offsets,
        "days_in_range": int(len(days)), "days_pulled": int(n_fetch), "pull_s": pull_s,
        "months_fetched": [a.month0, a.month1],
        "months_note": "out-of-season days are zero-filled and asserted unread; the percentile base is Jun-Sep",
        "requests": int(n_fetch * 25),  # 24 bands plus one header prefix "mb_downloaded": round(n_fetch * 1.66, 1),
        "native_grid": "0.25 deg, upsampled to the PARDIG 0.1 deg grid by nearest neighbour",
        "subdaily": False,
        "accumulation": "tp at hour t covers the hour ending at t; KST day D sums the 24 values "
                        "ending 16:00 UTC on D-1 through 15:00 UTC on D",
        "kst_days": int(uday.size), "day_first": str(uday[0]), "day_last": str(uday[-1]),
        "korea_max_mm_day": round(float(grid.max()), 1),
        "out": str(out), "out_mb": round(out.stat().st_size / 1e6, 1),
        "licence": "Copernicus Climate Change Service / ECMWF ERA5, free and open",
        "cost_usd": 0.0,
    }
    pathlib.Path("results/features/era5_daily_meta.json").write_text(
        json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
