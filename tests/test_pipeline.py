"""The evaluation pipeline end to end on CPU, on a tiny synthetic Korea.

Synthetic daily rain for two products (named as the real ones so the summary's lookups run) on a
6x6 grid, a handful of storm windows with landslide
cells, and flat terrain go through the same scripts the README runs:
rain/build_window_features.py -> eval/run_comparison.py -> eval/write_results.py.
Nothing here downloads data or reads the KOGL labels, so it runs from a fresh clone in about a
minute. It checks that the steps connect and that a small sample does not crash the summaries;
it does not check any number in the post.
"""
import json
import os
import pathlib
import subprocess
import sys
import zipfile

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
PY = sys.executable
LAT = np.round(np.arange(35.0, 35.6, 0.1), 1)
LON = np.round(np.arange(127.0, 127.6, 0.1), 1)
YEARS = range(2021, 2025)  # the temporal view tests on 2024 onwards
STORMS = [("2021-07-05", "2021-07-08"), ("2021-08-22", "2021-08-24"),
          ("2022-08-08", "2022-08-10"), ("2022-09-04", "2022-09-06"),
          ("2023-07-09", "2023-07-12"), ("2023-08-09", "2023-08-11"),
          ("2024-07-08", "2024-07-10"), ("2024-09-19", "2024-09-21")]


def run(*args, cwd=ROOT):
    return subprocess.run([PY, *map(str, args)], cwd=cwd, check=True, capture_output=True,
                          text=True, env={**os.environ, "PYTHONHASHSEED": "0"})


def make_inputs(d):
    rng = np.random.default_rng(0)
    days = np.concatenate([np.arange(np.datetime64(f"{y}-06-01"), np.datetime64(f"{y}-10-01"))
                           for y in YEARS])
    shape = (LAT.size, LON.size, days.size)
    base = rng.gamma(0.4, 6.0, shape)
    hot = np.zeros((LAT.size, LON.size), dtype=bool)
    hot[:3, :3] = True  # the landslide corner: always wetter during storms
    pos = []
    for s, e in STORMS:
        sel = (days >= np.datetime64(s)) & (days <= np.datetime64(e))
        base[:, :, sel] += 40.0
        base[np.ix_(hot.any(1), hot.any(0), np.where(sel)[0])] += 60.0
        for i, j in zip(*np.where(hot)):
            if rng.random() < 0.7:
                pos.append({"win_start": s, "win_end": e, "lat": LAT[i], "lon": LON[j], "n": 1})
    feat = d / "features"
    feat.mkdir()
    for tag, noise in (("pardig_utc", 0.0), ("imerg_final", 25.0)):
        acc = np.clip(base + rng.normal(0, noise, shape), 0, None).astype(np.float32)
        extra = {"peak1h_mm": acc / 6, "peak3h_mm": acc / 3} if tag == "pardig_utc" else {}
        np.savez(feat / f"{tag}_daily.npz", acc1d_mm=acc, lat=LAT, lon=LON,
                 days=days.astype(str), **extra)
    lab = pd.DataFrame([{"win_start": s, "win_end": e, "win_kind": "rain"}
                        for s, e in STORMS for _ in range(3)])
    lab.to_parquet(d / "kfs.parquet", index=False)
    pd.DataFrame(pos).to_parquet(d / "positives.parquet", index=False)
    ter = {k: rng.random((LAT.size, LON.size)) for k in
           ("slope_mean", "slope_max", "relief", "f10", "f15", "f25", "curv_mean",
            "concave_frac", "elev_mean")}
    np.savez(d / "terrain.npz", lat=LAT, lon=LON, land_frac=np.ones((LAT.size, LON.size)), **ter)
    return feat


def test_pipeline(tmp_path):
    feat = make_inputs(tmp_path)
    for tag in ("pardig_utc", "imerg_final"):
        run("rain/build_window_features.py", "--daily", feat / f"{tag}_daily.npz",
            "--labels", tmp_path / "kfs.parquet", "--tag", tag, "--out-dir", feat)
        w = pd.read_parquet(feat / f"windows_{tag}.parquet")
        assert set(w["win_kind"]) == {"rain", "negative"}
        assert w[f"{tag}_w_acc1d_pct"].between(0, 100).all()
    meta = json.loads((feat / "windows_pardig_utc_meta.json").read_text())
    assert meta["positive_windows"] == len(STORMS) and meta["has_subdaily"]

    raw = tmp_path / "results" / "raw" / "cpu-test"
    out = raw / "imerg_final_all.json"
    run("eval/run_comparison.py", "--products", "pardig_utc,imerg_final", "--feature-dir", feat,
        "--labels", tmp_path / "positives.parquet", "--terrain", tmp_path / "terrain.npz",
        "--views", "window,temporal", "--out", out)
    res = json.loads(out.read_text())
    assert res["windows_with_a_positive"] == len(STORMS)
    assert res["shared_features"] and not any("peak" in f for f in res["shared_features"])
    win = res["views"]["window"]
    assert 0.5 < win["pardig_utc"]["roc_auc"] <= 1 and "within_block" in win["pardig_utc"]
    assert "pardig_utc_minus_imerg_final" in res["paired_bootstrap_window_view"]
    assert set(res["_meta"]) >= {"git_sha", "git_dirty", "machine"}
    assert "host" not in res["_meta"]
    # the label set and every feature file read are hashed, since git_sha cannot pin them (R8-3)
    hashed = res["_meta"]["inputs_sha256"]
    assert any(k.endswith(".parquet") and "windows_" in k for k in hashed)
    assert all(v and len(v) == 64 for v in hashed.values())

    # the rain-matched set on a product that is not in the model
    run("eval/run_comparison.py", "--products", "pardig_utc", "--feature-dir", feat,
        "--labels", tmp_path / "positives.parquet", "--terrain", tmp_path / "terrain.npz",
        "--views", "window", "--negatives", "rain_matched", "--match-on", "imerg_final",
        "--out", raw / "rm.json")
    rm = json.loads((raw / "rm.json").read_text())
    assert rm["matching"]["match_on"] == ["imerg_final"] and rm["rows"] < res["rows"]

    # results.md from a run that has only the primary file: the summary must not crash
    acc = {"criteria": {"events_placed": 10}, "rows_in_source": 12, "placed_pct": 83.3,
           "windows": len(STORMS), "positive_cell_windows": len(pd.read_parquet(
               tmp_path / "positives.parquet")),
           "geocoding_error_km": {"median": 1.0, "p90": 2.0},
           "effective_sample_size_warning": "synthetic data"}
    (tmp_path / "results" / "labels_summary").mkdir()
    (tmp_path / "results" / "labels_summary" / "acceptance.json").write_text(json.dumps(acc))
    doc = tmp_path / "docs" / "results.md"
    doc.parent.mkdir()
    run(ROOT / "eval/write_results.py", "--run-tag", "cpu-test", "--out", doc, cwd=tmp_path)
    text = doc.read_text()
    assert "cpu-test" in text and "## The evaluation set" in text
    assert str(tmp_path) not in text and "/home/" not in text


def test_label_loader_reads_the_served_zip(tmp_path):
    """data.go.kr serves a zip holding a CP949 CSV (R7-1); a UTF-8 copy must read the same."""
    head = ("연도,순번,재난구분,시설구분_등급,상세주소_시도,상세주소_시군구,상세주소_읍면도,"
            "상세주소_리,피해물량(ha)\n")
    rows = ("2023,1,2023-07-09~07-19 집중호우,산림,경상북도,예천군,은풍면,동사리,0.5\n"
            "2023,2,제6호 태풍 '카눈',산림,강원특별자치도,삼척시,도계읍,,0.2\n")
    csv = (head + rows).encode("cp949")
    z = tmp_path / "served.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("braille.brf", b"x")
        f.writestr("전국 산사태 발생 이력(21년~25년).csv", csv)
    u = tmp_path / "utf8.csv"
    u.write_text(head + rows, encoding="utf-8-sig")
    outs = []
    for src in (z, u):
        o = tmp_path / src.stem
        run("labels/load_kfs_csv.py", src, "--out-dir", o)
        outs.append(pd.read_parquet(o / "labels/raw/kfs_15125006.parquet"))
        s = json.loads((o / "results/labels_summary/labels_summary.json").read_text())
        assert s["n_distinct_windows"] == 2 and s["parquet"] == "labels/raw/kfs_15125006.parquet"
    assert outs[0].equals(outs[1])
    assert list(outs[0]["win_kind"]) == ["rain", "typhoon"]
