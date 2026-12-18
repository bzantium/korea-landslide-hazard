"""M2 comparator: NASA IMERG daily precipitation over Korea, by OPeNDAP hyperslab.

One request returns the whole Korea box for one day, so a decade is 3,653 requests of a few KB each
rather than a bulk download. That is why this runs on this machine and not on a VM: the Earthdata
credentials live in the owner's own `~/.netrc` and must not be copied anywhere, and at a few KB a
request there is nothing to gain from moving the job.

  Final: GPM_3IMERGDF.07/YYYY/MM/3B-DAY.MS.MRG.3IMERG.YYYYMMDD-S000000-E235959.V07B.nc4
  Late:  GPM_3IMERGDL.07/YYYY/MM/3B-DAY-L.MS.MRG.3IMERG.YYYYMMDD-S000000-E235959.V07B.nc4
  Early: GPM_3IMERGDE.07/YYYY/MM/3B-DAY-E.MS.MRG.3IMERG.YYYYMMDD-S000000-E235959.V07B.nc4

Index order is `precipitation[time][lon][lat]`, longitude FIRST, which is unusual and is confirmed
from each product's own .dds. Units are mm/day. The Korea indices are computed from the documented
0.1 deg global grid and then CHECKED against the file's own coordinate arrays on the first call,
because an index computed from documentation is a guess until something reads the axis back.

Credentials: never read, printed, copied or committed. curl is handed `--netrc` and a cookie jar in
a scratch directory, and the jar is treated as a credential too. Earthdata's OAuth redirect is why
the cookie jar is needed at all: the first request bounces through urs.earthdata.nasa.gov.

Day convention: the IMERG daily product is a UTC day, so a KST day cannot be formed from it exactly.
This arm therefore compares UTC-day accumulations across products, and the PARDIG arm is recomputed
on UTC days for that comparison rather than silently mixing conventions. The window features are
maxima over multi-day windows, so a one-day boundary shift matters far less here than it would for a
single-day label, but the asymmetry is real and the post states it.

Usage: python rain/extract_imerg.py --product final [--start 2016-01-01] [--end 2025-12-31]
"""

import argparse
import concurrent.futures as cf
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np
import pandas as pd

# GES DISC runs several OPeNDAP front ends behind separate names. gpm1 refused every connection
# part way through this build (curl exit 7, "connection refused" in 200 ms, with the same refusal
# outside the sandbox and when pinned to its IPv4 address, while urs.earthdata.nasa.gov answered
# normally), so the host is chosen at startup from the ones that are actually up rather than being
# a constant. A whole decade of pulling should not depend on one name resolving to one healthy box.
HOSTS = ["https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3",
         "https://gpm2.gesdisc.eosdis.nasa.gov/opendap/GPM_L3"]


def pick_host(hosts=HOSTS, timeout=20):
    for h in hosts:
        root = h.split("/opendap")[0] + "/"
        p = subprocess.run(["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}",
                            "--max-time", str(timeout), root],
                           capture_output=True, text=True)
        if p.stdout.strip() == "200":
            print(f"opendap host: {h}", flush=True)
            return h
        print(f"  {root} unreachable (http {p.stdout.strip() or '000'}), trying the next",
              flush=True)
    raise RuntimeError("no GES DISC OPeNDAP host answered")
PRODUCTS = {
    "final": ("GPM_3IMERGDF.07", "3B-DAY.MS.MRG.3IMERG.{ymd}-S000000-E235959.V07B.nc4"),
    "late": ("GPM_3IMERGDL.07", "3B-DAY-L.MS.MRG.3IMERG.{ymd}-S000000-E235959.V07B.nc4"),
    "early": ("GPM_3IMERGDE.07", "3B-DAY-E.MS.MRG.3IMERG.{ymd}-S000000-E235959.V07B.nc4"),
}
# Korea box on IMERG's 0.1 deg grid (lon -179.95..179.95, lat -89.95..89.95), inclusive.
LON_I0, LON_I1 = 3055, 3097
LAT_I0, LAT_I1 = 1230, 1287
FILL = -9999.9


class Session:
    """curl with --netrc and disposable cookie jars, inside one 0700 scratch directory.

    One warm-up request writes a jar; every worker then gets its own copy and uses it read-only.
    Sharing one writable jar across threads races and loses the session mid-pull, and the cookie is
    itself a credential, so it lives only here and the directory is removed in a finally block.
    """

    def __init__(self, workers=1):
        self.dir = tempfile.mkdtemp(prefix="imerg-", dir=os.environ.get("TMPDIR", "/tmp"))
        os.chmod(self.dir, 0o700)
        self.jar = os.path.join(self.dir, "cookies.txt")
        self.workers = workers
        self._jars = {}

    def jar_for(self, wid):
        """A per-worker copy of the warmed-up jar."""
        if wid not in self._jars:
            j = os.path.join(self.dir, f"cookies.{wid}.txt")
            if os.path.exists(self.jar):
                shutil.copyfile(self.jar, j)
                os.chmod(j, 0o600)
            self._jars[wid] = j
        return self._jars[wid]

    def get(self, url, retries=6, wid=None, write_jar=False):
        jar = self.jar if write_jar else (self.jar_for(wid) if wid is not None else self.jar)
        cmd = ["curl", "-sS", "-L", "-g", "--netrc", "--cookie", jar,
               "--retry", "2", "--max-time", "120", "--fail"]
        if write_jar:
            cmd += ["--cookie-jar", jar]
        # -g turns off curl's URL globbing: an OPeNDAP hyperslab is full of square brackets and
        # curl otherwise reads them as a glob range and exits 3.
        for i in range(retries):
            p = subprocess.run(cmd + [url], capture_output=True, text=True)
            if p.returncode == 0 and p.stdout:
                return p.stdout
            # curl exits 22 under --fail for an HTTP error, which here means the day is simply not
            # published: IMERG Final runs about three and a half months behind, so those dates
            # return 404 forever. Retrying them cost this script roughly twenty minutes of backoff
            # against ninety days of data that does not exist. A missing day is a fact about the
            # archive, so it fails once and immediately.
            if p.returncode == 22:
                raise FileNotFoundError(f"not published: "
                                        f"{url.split('?')[0].rsplit('/', 1)[-1]}")
            # Never echo stderr verbatim: a curl error can repeat a redirect URL carrying a token.
            if i == retries - 1:
                raise RuntimeError(f"request failed after {retries} tries "
                                   f"(curl exit {p.returncode}); URL path "
                                   f"{url.split('?')[0].rsplit('/', 1)[-1]}")
            # GES DISC drops connections when several jobs hammer it at once (curl 7),
            # so back off properly rather than giving up after a few seconds.
            time.sleep(min(30, 3 * 2 ** i))


    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def parse_ascii(text, expect_shape):
    """Values out of an OPeNDAP .ascii response, in order."""
    nums = []
    for line in text.splitlines():
        if "," not in line:
            continue
        body = line.split(",", 1)[1] if re.match(r"^\[", line) else line
        for tok in body.split(","):
            tok = tok.strip()
            if re.fullmatch(r"[-+0-9.eE]+", tok or ""):
                nums.append(float(tok))
    a = np.array(nums, dtype=np.float64)
    want = int(np.prod(expect_shape))
    if a.size < want:
        raise ValueError(f"expected {want} values, parsed {a.size}")
    return a[-want:].reshape(expect_shape)


def missing_note(product, missing):
    """What the missing days are, counted from the dates rather than assumed (E4-7)."""
    ms = [m for m in missing if 6 <= int(m[5:7]) <= 9]
    lab = [m for m in ms if 2021 <= int(m[:4]) <= 2025]
    why = ("IMERG Final runs about three and a half months behind, so the trailing dates are not "
           "published yet" if product == "final" else
           "IMERG Early has scattered days with no file in the archive")
    return (f"{why}. {len(missing)} days missing; {len(ms)} in June-September (the percentile "
            f"base), {len(lab)} of them in the 2021-2025 label years"
            + (f" ({', '.join(lab)})" if lab else "") + ". Window features skip them (E4-1).")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--product", default="final", choices=sorted(PRODUCTS))
    ap.add_argument("--start", default="2016-01-01")
    ap.add_argument("--end", default="2025-12-31")
    ap.add_argument("--out", default=None)
    ap.add_argument("--threads", type=int, default=6,
                    help="GES DISC tolerates a handful of parallel requests; do not raise this far")
    a = ap.parse_args(argv)

    sub, fname = PRODUCTS[a.product]
    days = pd.date_range(a.start, a.end, freq="D")
    out = pathlib.Path(a.out or f"results/features/imerg_{a.product}_daily.npz")
    nlon, nlat = LON_I1 - LON_I0 + 1, LAT_I1 - LAT_I0 + 1

    host = pick_host()
    s = Session(workers=a.threads)
    t0 = time.time()
    try:
        # ---- check the grid indices against the file's own axes ------------------
        d0 = days[len(days) // 2]
        base = (f"{host}/{sub}/{d0:%Y/%m}/" + fname.format(ymd=f"{d0:%Y%m%d}"))
        lon_ax = parse_ascii(s.get(f"{base}.ascii?lon[{LON_I0}:1:{LON_I1}]", write_jar=True),
                             (nlon,))
        lat_ax = parse_ascii(s.get(f"{base}.ascii?lat[{LAT_I0}:1:{LAT_I1}]", write_jar=True),
                             (nlat,))
        assert abs(lon_ax[0] - 125.55) < 0.06 and abs(lon_ax[-1] - 129.75) < 0.06, \
            f"longitude index wrong: got {lon_ax[0]}..{lon_ax[-1]}"
        assert abs(lat_ax[0] - 33.05) < 0.06 and abs(lat_ax[-1] - 38.75) < 0.06, \
            f"latitude index wrong: got {lat_ax[0]}..{lat_ax[-1]}"
        print(f"grid checked against {d0.date()}: lon {lon_ax[0]:.2f}..{lon_ax[-1]:.2f}, "
              f"lat {lat_ax[0]:.2f}..{lat_ax[-1]:.2f}", flush=True)

        # ---- pull ----------------------------------------------------------------
        grid = np.full((nlat, nlon, len(days)), np.nan, dtype=np.float32)
        failed = []
        unpublished = []
        done = {"n": 0}
        lock = threading.Lock()

        def pull(i):
            d = days[i]
            u = (f"{host}/{sub}/{d:%Y/%m}/" + fname.format(ymd=f"{d:%Y%m%d}")
                 + f".ascii?precipitation[0:1:0][{LON_I0}:1:{LON_I1}][{LAT_I0}:1:{LAT_I1}]")
            try:
                v = parse_ascii(s.get(u, wid=threading.get_ident()), (nlon, nlat))
            except FileNotFoundError:
                # Not an error: the archive does not go up to this date yet.
                unpublished.append(str(d.date()))
                return
            except Exception as e:
                failed.append(str(d.date()))
                print(f"  {d.date()} failed: {type(e).__name__}", flush=True)
                return
            v = np.where(v <= FILL + 1, np.nan, v)
            grid[:, :, i] = v.T  # (lon, lat) -> (lat, lon)
            with lock:
                done["n"] += 1
                n = done["n"]
            if n % 200 == 0:
                print(f"  {n}/{len(days)} days, {time.time() - t0:.0f}s, "
                      f"{len(failed)} failed", flush=True)

        with cf.ThreadPoolExecutor(max_workers=a.threads) as ex:
            list(ex.map(pull, range(len(days))))
    finally:
        s.close()

    wall = round(time.time() - t0, 1)
    # IMERG latitude runs south-up like PARDIG's store but our feature grid is built from
    # pardig_daily.npz, so align explicitly rather than assuming.
    pard = np.load("results/features/pardig_daily.npz")
    tlat, tlon = pard["lat"], pard["lon"]
    li = np.abs(tlat[:, None] - lat_ax[None, :]).argmin(axis=1)
    oi = np.abs(tlon[:, None] - lon_ax[None, :]).argmin(axis=1)
    aligned = grid[li][:, oi].astype(np.float32)

    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, acc1d_mm=aligned, lat=tlat, lon=tlon,
                        days=np.array([f"{d:%Y-%m-%d}" for d in days]))
    meta = {
        "product": f"imerg_{a.product}", "collection": sub,
        "route": "OPeNDAP ascii hyperslab, one request per day, a few KB each",
        "index_order": "precipitation[time][lon][lat], longitude first, confirmed from .dds",
        "grid_checked_on": str(d0.date()),
        "lon_axis": [float(lon_ax[0]), float(lon_ax[-1])],
        "lat_axis": [float(lat_ax[0]), float(lat_ax[-1])],
        "days_requested": int(len(days)), "days_failed": failed,
        "days_unpublished": len(unpublished),
        "days_unpublished_range": ([unpublished[0], unpublished[-1]]
                                   if unpublished else []),
        "unpublished_note": missing_note(a.product, unpublished),
        "requests": int(len(days) + 2), "wall_s": wall,
        "day_convention": "UTC day, unlike the PARDIG arm's KST day; stated in the post",
        "subdaily": False, "units": "mm/day",
        "korea_max_mm_day": round(float(np.nanmax(aligned)), 1),
        "nan_fraction": round(float(np.isnan(aligned).mean()), 4),
        "out": str(out), "out_mb": round(out.stat().st_size / 1e6, 1),
        "credentials": "owner's ~/.netrc via curl --netrc; never read, copied or logged",
        "cost_usd": 0.0,
    }
    pathlib.Path(f"results/features/imerg_{a.product}_daily_meta.json").write_text(
        json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1))
    if failed:
        print(f"WARNING: {len(failed)} days failed", file=sys.stderr)


if __name__ == "__main__":
    main()
