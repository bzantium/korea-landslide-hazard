"""The post's cover candidates (v2), drawn with plotkit's cover canvas. No words on any of them.

The idea, as a relation: hold the landslide model fixed, swap only the rain, and the sharper rain
map (PARDIG) catches more of the landslides than the coarser one (IMERG). The three candidates draw
that one relation three ways, on surfaces taken from wet terrain and rain (moss night, lichen
overcast, wet slate), none of them the navy and off-white print, the warm film strip or the dark
blue loom photo of the blog's latest covers.

  1  split   the same hillside map twice under the same alert budget: a coarse, blocky rain grid
             lights big cells that hold few of the slide scars; a fine rain grid lights small cells
             that sit on the rain bands and hold many more (true-to-mechanism: equal lit area)
  2  curtain a mountain range in side view under a rain curtain whose streaks run from coarse
             (left) to fine (right); the slide scars on the slopes light up more and more toward
             the fine side
  3  lens    a hillside map at night under a blurred rain glow, scars dim; a lens shows the same
             rain sharp, and every scar under it lights up

The old candidates (A contour, B zoom, C ridges: "finds the storm, not the hillside") are in git
history before this file was rewritten.

Usage: python figures/cover.py [OUTDIR]   (default docs/figures/cover/v2/)
       python figures/cover.py v3         (cover 1 redrawn on one grid size: docs/figures/cover/v3/)
"""

import math
import pathlib
import sys

import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Polygon, Rectangle

import plotkit as pk

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "v3" else "docs/figures/cover/v2")
TITLE = "Google's PARDIG Beats NASA's IMERG at Spotting Korean Landslides"

# surfaces: bg, ink, ink2, line, accent (a caught scar), accent2 (rain)
MOSS = pk.Surface("moss-night", "#17211c", "#eef1e8", "#8a9a8c", "#33443a", "#ff7a33", "#9fe0e6")
LICHEN = pk.Surface("lichen", "#cfd6c6", "#1d2621", "#5b6b62", "#9aa898", "#d4471d", "#3c5866")
SLATE = pk.Surface("wet-slate", "#2a3236", "#e8ecea", "#7b8a8c", "#3d494d", "#ff8a3d", "#bfe7ef")


def terrain_height(shape, seed=3, scales=(40, 16, 6, 2.5), weights=(1.0, 0.55, 0.25, 0.08)):
    """A made-up mountain relief (no real place): ridged noise summed over a few scales."""
    from scipy.ndimage import gaussian_filter
    rng = np.random.default_rng(seed)
    z = np.zeros(shape)
    for sc, w in zip(scales, weights):
        nz = gaussian_filter(rng.standard_normal(shape), sc)
        nz /= nz.std()
        z += w * (1 - np.abs(nz))  # ridged: sharp crests, soft valleys
    return z


def hillshade(z, dx, az=315, alt=40, exag=6.0):
    """Lambertian shading of a height grid, lit from the north-west."""
    gy, gx = np.gradient(z * exag, dx)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    a, e = math.radians(az), math.radians(alt)
    return np.clip(np.sin(e) * np.sin(slope) + np.cos(e) * np.cos(slope) * np.cos(a - aspect), 0, 1)


def scar(ax, x, y, color, length=2.6, angle=-70, z=6, edge=None):
    """A slide scar: a narrow tongue down the slope."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    w = length * 0.34
    pts = [(x - px * w * 0.5, y - py * w * 0.5), (x + px * w * 0.5, y + py * w * 0.5),
           (x + ux * length + px * w, y + uy * length + py * w),
           (x + ux * length * 1.18, y + uy * length * 1.18),
           (x + ux * length - px * w, y + uy * length - py * w)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=color, lw=0.8 if edge else 0,
                         edgecolor=edge or "none", zorder=z))


def bands(gx, gy, seed, count, width=2.0, xr=(0, 160), yr=(0, 90)):
    """A storm made of narrow rain bands: the detail a coarse grid averages away."""
    rng = np.random.default_rng(seed)
    r = np.zeros_like(gx)
    for _ in range(count):
        cx, cy = rng.uniform(*xr), rng.uniform(*yr)
        ang = rng.uniform(0.35, 0.85)
        u = (gx - cx) * math.cos(ang) + (gy - cy) * math.sin(ang)
        v = -(gx - cx) * math.sin(ang) + (gy - cy) * math.cos(ang)
        r += rng.uniform(0.6, 1.0) * np.exp(-(u / rng.uniform(9, 18)) ** 2 - (v / width) ** 2)
    return r


def sample_on(field, gx, gy, k, rng, power=1.5):
    """k points drawn where the field is high (slides follow the heaviest rain)."""
    p = field.ravel() ** power
    idx = rng.choice(p.size, k, replace=False, p=p / p.sum())
    return [(gx.ravel()[i], gy.ravel()[i]) for i in idx]


C1 = {"rain": 23, "scars": 1}  # seeds picked so the two counts sit near the post's 46% and 64%


def cover_1(verbose=True):
    """The same hillside map twice, the same alert area; the fine rain grid's cells hold more scars."""
    fig, ax, s = pk.cover_canvas(MOSS)
    pw, ph = 74.0, 82.0          # one panel, in cover units
    y0 = 4.0
    n = 296
    m = round(n * ph / pw)
    gx, gy = np.meshgrid((np.arange(n) + 0.5) * pw / n, (np.arange(m) + 0.5) * ph / m)
    shade = hillshade(terrain_height((m, n), seed=7, scales=(30, 12, 5, 2)), pw / n, exag=5)
    land = LinearSegmentedColormap.from_list("t", ["#16231b", "#2c4033", "#53705b"])
    rain = bands(gx, gy, C1["rain"], 8, width=2.4, xr=(0, pw), yr=(0, ph))
    rng = np.random.default_rng(C1["scars"])
    pts = sample_on(rain, gx, gy, 20, rng) + [(rng.uniform(4, pw - 4), rng.uniform(4, ph - 4))
                                              for _ in range(4)]
    budget = 0.18  # the same share of the map lit on both panels
    got = []
    for ox, k in ((4.0, 4), (82.0, 16)):
        ax.imshow(shade, extent=(ox, ox + pw, y0, y0 + ph), origin="lower", cmap=land,
                  interpolation="bilinear", zorder=1)
        ny = round(k * ph / pw)
        cw, ch = pw / k, ph / ny
        ix = np.minimum((gx / cw).astype(int), k - 1)
        iy = np.minimum((gy / ch).astype(int), ny - 1)
        means = np.zeros((ny, k))
        np.add.at(means, (iy, ix), rain)
        means /= np.bincount((iy * k + ix).ravel(), minlength=ny * k).reshape(ny, k)
        hit = means >= np.quantile(means, 1 - budget)
        for j in range(ny):
            for i in range(k):
                x, y = ox + i * cw, y0 + j * ch
                if hit[j, i]:
                    ax.add_patch(Rectangle((x, y), cw, ch, facecolor=s.accent2, alpha=0.30, lw=0,
                                           zorder=2))
                    ax.add_patch(Rectangle((x, y), cw, ch, facecolor="none", edgecolor=s.accent2,
                                           lw=2.6 if k < 8 else 1.3, zorder=4))
                else:
                    ax.add_patch(Rectangle((x, y), cw, ch, facecolor="none", edgecolor="#0d1410",
                                           alpha=0.55, lw=1.6 if k < 8 else 0.6, zorder=3))
        c = 0
        for (px, py) in pts:
            on = hit[min(int(py / ch), ny - 1), min(int(px / cw), k - 1)]
            c += on
            scar(ax, ox + px, y0 + py, s.accent if on else "#a3b0a6", length=2.8,
                 z=6 if on else 5)
        got.append(int(c))
    if verbose:
        print(f"cover-1: {got[0]} of {len(pts)} scars caught on the coarse grid, {got[1]} on the fine")
    return fig, got, len(pts)



C1V3 = {"rain": 23, "scars": 3, "est": 2}  # seeds picked so the counts sit near the post's 46% and 64%


def cover_1_v3(verbose=True, seeds=None):
    """v3 of cover 1: the same hillside map twice, the SAME grid on both (both rain products are
    about 9 km), the same number of lit cells. Left, the cells are picked by a rough estimate of the
    storm (blurred and a little off), so part of them miss the rain band and its scars; right, they
    are picked by a sharper estimate and follow the band. The catch stays modest on both sides."""
    sd = dict(C1V3, **(seeds or {}))
    from scipy.ndimage import gaussian_filter, shift as nd_shift
    fig, ax, s = pk.cover_canvas(MOSS)
    pw, ph = 74.0, 82.0
    y0 = 4.0
    n = 296
    m = round(n * ph / pw)
    gx, gy = np.meshgrid((np.arange(n) + 0.5) * pw / n, (np.arange(m) + 0.5) * ph / m)
    shade = hillshade(terrain_height((m, n), seed=7, scales=(30, 12, 5, 2)), pw / n, exag=5)
    land = LinearSegmentedColormap.from_list("t", ["#16231b", "#2c4033", "#53705b"])
    rain = bands(gx, gy, sd["rain"], 8, width=2.4, xr=(0, pw), yr=(0, ph))
    rng = np.random.default_rng(sd["scars"])
    pts = sample_on(rain, gx, gy, 16, rng) + [(rng.uniform(4, pw - 4), rng.uniform(4, ph - 4))
                                              for _ in range(8)]
    erng = np.random.default_rng(sd["est"])
    px_per_unit = n / pw
    rough = gaussian_filter(rain, 9 * px_per_unit)  # smeared out
    rough = nd_shift(rough, (erng.uniform(-6, 6) * px_per_unit, erng.uniform(-6, 6) * px_per_unit),
                     mode="nearest")                 # and a little off
    noise = gaussian_filter(erng.standard_normal(rain.shape), 6 * px_per_unit)
    rough = rough + 0.35 * rough.std() * noise / noise.std()
    sharp = gaussian_filter(rain, 1.5 * px_per_unit)
    k = 12                                           # the same grid on both panels
    ny = round(k * ph / pw)
    cw, ch = pw / k, ph / ny
    ix = np.minimum((gx / cw).astype(int), k - 1)
    iy = np.minimum((gy / ch).astype(int), ny - 1)
    cnt = np.bincount((iy * k + ix).ravel(), minlength=ny * k).reshape(ny, k)
    lit = round(0.18 * k * ny)                        # the same number of lit cells
    got = []
    from matplotlib.colors import to_rgb
    veil = np.zeros(rain.shape + (4,))
    veil[..., :3] = to_rgb("#dff6f8")
    veil[..., 3] = 0.58 * np.clip(rain / np.quantile(rain, 0.995), 0, 1) ** 1.3  # the real storm, same on both
    for ox, field in ((4.0, rough), (82.0, sharp)):
        ax.imshow(shade, extent=(ox, ox + pw, y0, y0 + ph), origin="lower", cmap=land,
                  interpolation="bilinear", zorder=1)
        ax.imshow(veil, extent=(ox, ox + pw, y0, y0 + ph), origin="lower",
                  interpolation="bilinear", zorder=1.5)
        means = np.zeros((ny, k))
        np.add.at(means, (iy, ix), field)
        means /= cnt
        order = np.argsort(means.ravel())[::-1][:lit]
        hit = np.zeros(ny * k, bool)
        hit[order] = True
        hit = hit.reshape(ny, k)
        for j in range(ny):
            for i in range(k):
                x, y = ox + i * cw, y0 + j * ch
                if hit[j, i]:
                    ax.add_patch(Rectangle((x, y), cw, ch, facecolor=s.accent2, alpha=0.30, lw=0,
                                           zorder=2))
                    ax.add_patch(Rectangle((x, y), cw, ch, facecolor="none", edgecolor=s.accent2,
                                           lw=1.8, zorder=4))
                else:
                    ax.add_patch(Rectangle((x, y), cw, ch, facecolor="none", edgecolor="#0d1410",
                                           alpha=0.55, lw=0.9, zorder=3))
        c = 0
        for (px, py) in pts:
            on = hit[min(int(py / ch), ny - 1), min(int(px / cw), k - 1)]
            c += on
            scar(ax, ox + px, y0 + py, s.accent, length=2.8, z=6)  # same scars on both sides
        got.append(int(c))
    if verbose:
        print(f"cover-1 v3: {got[0]} of {len(pts)} scars caught on the left, {got[1]} on the right")
    return fig, got, len(pts)

def cover_2():
    """A mountain range at dusk under rain that turns from a haze (left) to sharp streaks (right):
    under the haze the slide scars stay dark, under the sharp streaks they light up."""
    from scipy.ndimage import gaussian_filter
    fig, ax, s = pk.cover_canvas(LICHEN)
    rng = np.random.default_rng(4)
    # the rain as an image: thin slanted streaks, blurred less and less from left to right
    n, m = 800, 450
    gx, gy = np.meshgrid(np.linspace(0, 160, n), np.linspace(0, 90, m))
    streak = np.zeros((m, n))
    for _ in range(900):
        x, y = rng.uniform(-10, 170), rng.uniform(0, 95)
        ln = rng.uniform(4, 9)
        t = np.linspace(0, 1, 40)
        xi = np.clip(((x - 0.35 * ln * t) / 160 * (n - 1)).astype(int), 0, n - 1)
        yi = np.clip(((y - ln * t) / 90 * (m - 1)).astype(int), 0, m - 1)
        streak[yi, xi] = 1.0
    sig = (14, 7, 3, 1.2, 0.0)
    blurred = [gaussian_filter(streak, sg) if sg else streak for sg in sig]
    blurred = [b / b.max() for b in blurred]
    pos = gx[0] / 160 * (len(sig) - 1)
    rainimg = np.zeros_like(streak)
    for i, b in enumerate(blurred):
        w = np.clip(1 - np.abs(pos - i), 0, 1)
        rainimg += b * w[None, :]
    rgba = np.zeros((m, n, 4))
    rgba[..., :3] = np.array([0x2f, 0x4a, 0x58]) / 255
    rgba[..., 3] = np.clip(rainimg * 0.85, 0, 0.85)
    ax.imshow(rgba, extent=(0, 160, 0, 90), origin="lower", interpolation="bilinear", zorder=20)
    xs = np.linspace(-2, 162, 800)
    layers = 4
    fronts = []
    for k in range(layers):
        base = 62 - k * 15
        ph = rng.uniform(0, 6)
        yv = base + 8 * np.sin(xs / (11 + k) + ph) + 3.5 * np.sin(xs / 4.3 + 2 * ph) \
            + 1.3 * np.sin(xs / 1.5 + ph)
        ax.fill_between(xs, -1, yv, color=pk.mix("#97a596", "#1b2620", (k + 1) / layers), lw=0,
                        zorder=2 + 2 * k)
        fronts.append((k, yv))
    for k, yv in fronts[-2:]:
        for xx in np.arange(9 + 5 * (k % 2), 154, 10.0):
            xi = np.searchsorted(xs, xx)
            f = (xx - 9) / 145 + rng.uniform(-0.12, 0.12)
            on = f > 0.42
            scar(ax, xs[xi], max(yv[xi] - 1.2 - 5 * (k == layers - 1), 14.0),
                 s.accent if on else "#3a4740", length=5.0, angle=-84, z=21 if on else 3 + 2 * k)
    return fig


def cover_3():
    """A hillside map under a blurred rain glow, scars dark; a lens shows the rain sharp, and the
    scars under it light up."""
    from scipy.ndimage import gaussian_filter
    fig, ax, s = pk.cover_canvas(SLATE)
    n, m = 640, 360
    gx, gy = np.meshgrid((np.arange(n) + 0.5) * 160 / n, (np.arange(m) + 0.5) * 90 / m)
    shade = hillshade(terrain_height((m, n), seed=11, scales=(40, 16, 7), weights=(1.0, 0.5, 0.18)),
                      160 / n, exag=4)
    land = LinearSegmentedColormap.from_list("t", ["#151b1e", "#323d41", "#62706d"])
    rain = bands(gx, gy, 8, 22, width=1.3)
    rain /= rain.max()
    blur = gaussian_filter(rain, 18)
    blur /= blur.max()

    def tint(field, a):
        rgba = np.zeros(field.shape + (4,))
        rgba[..., :3] = np.array([0xbf, 0xe7, 0xef]) / 255
        rgba[..., 3] = np.clip(field, 0, 1) * a
        return rgba

    lx, ly, lr = 96.0, 47.0, 29.0  # the lens
    ax.imshow(shade, extent=(0, 160, 0, 90), origin="lower", cmap=land,
              interpolation="bilinear", zorder=1)
    ax.imshow(tint(blur, 0.42), extent=(0, 160, 0, 90), origin="lower",
              interpolation="bilinear", zorder=2)
    lens = Circle((lx, ly), lr, transform=ax.transData)
    im = ax.imshow(shade, extent=(0, 160, 0, 90), origin="lower", cmap=land,
                   interpolation="bilinear", zorder=7)
    im.set_clip_path(lens)
    im2 = ax.imshow(tint(rain * 1.4, 0.8), extent=(0, 160, 0, 90), origin="lower",
                    interpolation="bilinear", zorder=8)
    im2.set_clip_path(lens)
    rng = np.random.default_rng(3)
    pts = []
    for q in sample_on(rain, gx, gy, 200, rng, power=2.0):  # keep scars apart from each other
        if all(math.hypot(q[0] - a, q[1] - b) > 4.5 for a, b in pts):
            pts.append(q)
    for (px, py) in pts:
        d = math.hypot(px - lx, py - ly)
        if d < lr - 2:
            scar(ax, px, py, s.accent, length=3.2, z=9)
        elif d > lr + 2.5 and 6 < px < 154 and 5 < py < 85:
            scar(ax, px, py, "#7a888b", length=3.2, z=3)
    ax.add_patch(Circle((lx, ly), lr, facecolor="none", edgecolor="#dde6e4", lw=6, zorder=10))
    ax.add_patch(Circle((lx, ly), lr + 1.5, facecolor="none", edgecolor="#101619", lw=2.2,
                        zorder=10))
    a = math.radians(-42)
    hx, hy = lx + (lr + 1) * math.cos(a), ly + (lr + 1) * math.sin(a)
    ax.plot([hx, hx + 22 * math.cos(a)], [hy, hy + 22 * math.sin(a)], color="#dde6e4", lw=16,
            solid_capstyle="round", zorder=10)
    return fig


def main_v3(out=pathlib.Path("docs/figures/cover/v3")):
    out.mkdir(parents=True, exist_ok=True)
    print(pk.save_cover(cover_1_v3()[0], out / "cover-1.png"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, fn in (("cover-1", lambda: cover_1()[0]), ("cover-2", cover_2),
                     ("cover-3", cover_3)):
        paths.append(pk.save_cover(fn(), OUT / f"{name}.png"))
    sheet = pk.contact_sheet(paths, OUT / "sheet.png", cols=3, title=TITLE)
    print("\n".join(paths + [sheet]))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "v3":
        main_v3()
    else:
        main()
