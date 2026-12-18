"""P3: Copernicus DEM 30 m over Korea -- slope, and how much of Korea is steep enough to slide.

Two parts:
 (a) Korea-wide screening at ~120 m (decimation 4, served from the COG overviews): per 0.1 deg
     cell, mean and p90 slope and the fraction of pixels over 15 and 25 deg. Bounds how many
     PARDIG cells can host a landslide at all.
 (b) At two known event sites, the same window at full 30 m, to measure how much the 120 m
     screening understates slope.

Anonymous HTTPS, no account. Usage: python spikes/p3_terrain.py <out.json>
"""
import json, os, sys, time
import numpy as np
import rasterio
from rasterio.windows import from_bounds

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")

BASE = "https://copernicus-dem-30m.s3.amazonaws.com"
def url(lat, lon):
    n = f"Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM"
    return f"/vsicurl/{BASE}/{n}/{n}.tif"


def slope_deg(z, dx_m, dy_m):
    gy, gx = np.gradient(z.astype("float32"), dy_m, dx_m)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def main(out):
    res = {"tiles": [], "cells": [], "full_res_check": []}
    t_all = time.time()
    mb = 0.0
    cells = {}
    for lat in range(33, 39):
        for lon in range(124, 131):
            u = url(lat, lon)
            t0 = time.time()
            try:
                with rasterio.open(u) as src:
                    dec = 4
                    h, w = src.height // dec, src.width // dec
                    z = src.read(1, out_shape=(1, h, w))
                    tr = src.transform
                    nodata = src.nodata
            except Exception as e:
                res["tiles"].append({"tile": f"N{lat}E{lon}", "ok": False,
                                     "err": type(e).__name__})
                continue
            mb += z.nbytes / 1e6
            z = np.where((z == nodata) | (z < -100), np.nan, z)
            land = np.isfinite(z) & (z > 0)
            dlat = abs(tr.e) * dec
            dlon = abs(tr.a) * dec
            dy_m = dlat * 110540.0
            dx_m = dlon * 111320.0 * np.cos(np.radians(lat + 0.5))
            s = slope_deg(np.nan_to_num(z), dx_m, dy_m)
            res["tiles"].append({
                "tile": f"N{lat}E{lon}", "ok": True, "shape": [h, w],
                "pixel_m": [round(dx_m, 1), round(dy_m, 1)],
                "land_frac": round(float(land.mean()), 3),
                "read_s": round(time.time() - t0, 1),
            })
            print(f"N{lat}E{lon} land={land.mean():.2f} "
                  f"slope_mean={np.nanmean(np.where(land, s, np.nan)):.1f} "
                  f"({time.time()-t0:.0f}s)", flush=True)
            # aggregate into 0.1 deg cells
            npx = int(round(0.1 / dlat))
            for i in range(0, h - npx + 1, npx):
                for j in range(0, w - npx + 1, npx):
                    sl = s[i:i + npx, j:j + npx]
                    ld = land[i:i + npx, j:j + npx]
                    if ld.mean() < 0.5:
                        continue
                    clat = lat + 1 - (i + npx / 2) * dlat
                    clon = lon + (j + npx / 2) * dlon
                    v = sl[ld]
                    cells[(round(clat, 2), round(clon, 2))] = {
                        "mean": float(v.mean()), "p90": float(np.percentile(v, 90)),
                        "f15": float((v > 15).mean()), "f25": float((v > 25).mean()),
                        "land_frac": float(ld.mean()),
                    }
    allc = list(cells.values())
    arr = lambda k: np.array([c[k] for c in allc])
    res["korea_cells"] = {
        "n_land_cells_0p1deg": len(allc),
        "mean_slope_deg": {"median": round(float(np.median(arr("mean"))), 2),
                           "p90": round(float(np.percentile(arr("mean"), 90)), 2)},
        "n_cells_mean_slope_gt10": int((arr("mean") > 10).sum()),
        "n_cells_mean_slope_gt15": int((arr("mean") > 15).sum()),
        "n_cells_f15_gt_0p3": int((arr("f15") > 0.3).sum()),
        "n_cells_f25_gt_0p1": int((arr("f25") > 0.1).sum()),
        "note": "slope at ~120 m (decimation 4); understates 30 m slope, see full_res_check",
    }
    # (b) full 30 m over two event windows
    for name, clat, clon, lat, lon in [("Yecheon 2023", 36.65, 128.45, 36, 128),
                                       ("Gapyeong 2025", 37.83, 127.42, 37, 127)]:
        with rasterio.open(url(lat, lon)) as src:
            win = from_bounds(clon - 0.1, clat - 0.1, clon + 0.1, clat + 0.1, src.transform)
            z = src.read(1, window=win).astype("float32")
            tr = src.window_transform(win)
            mb += z.nbytes / 1e6
            dy_m = abs(tr.e) * 110540.0
            dx_m = abs(tr.a) * 111320.0 * np.cos(np.radians(clat))
            s30 = slope_deg(z, dx_m, dy_m)
            z4 = z[::4, ::4]
            s120 = slope_deg(z4, dx_m * 4, dy_m * 4)
        res["full_res_check"].append({
            "site": name, "shape_30m": list(z.shape),
            "pixel_m_30": [round(dx_m, 1), round(dy_m, 1)],
            "elev_m": [round(float(z.min())), round(float(z.max()))],
            "slope30_mean": round(float(s30.mean()), 2),
            "slope30_p90": round(float(np.percentile(s30, 90)), 2),
            "slope30_f25": round(float((s30 > 25).mean()), 3),
            "slope120_mean": round(float(s120.mean()), 2),
            "slope120_p90": round(float(np.percentile(s120, 90)), 2),
            "slope120_f25": round(float((s120 > 25).mean()), 3),
        })
        print(res["full_res_check"][-1], flush=True)
    res["mb_decoded"] = round(mb, 1)
    res["wall_s"] = round(time.time() - t_all, 1)
    print(json.dumps(res["korea_cells"], indent=1))
    with open(out, "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results/probe/p3_terrain.json")
