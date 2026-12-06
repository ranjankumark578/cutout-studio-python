"""
cutout_fix.py - in-app version of fix_cutout.py (Chaquopy on Android, PyInstaller on Windows).

Differences from fix_cutout.py
  * needs only numpy, scipy, pillow (no OpenCV, no SIFT, no screenshot step)
  * the user's circles arrive as polygons (original-photo pixel coordinates)
  * each circle has a mode chosen by the user instead of being guessed from coordinates
  * every circle is processed in a cropped window, so large photos do not run out of memory

Entry point
  fix(cutout_png: bytes, original_img: bytes, regions_json: str) -> bytes (PNG)

regions_json example
  [{"mode": "rebuild", "points": [[x, y], [x, y], ...]},
   {"mode": "key",     "points": [...]},
   {"mode": "trim",    "points": [...]}]

Modes (same maths as fix_cutout.py)
  rebuild  hair/head area cut too hard: alpha from colour distance to the local wall colour (stage 1 'head')
  key      area whose subject is strongly blue (e.g. shirt/shoulder): alpha from blue-ness (stage 1 'shoulder')
  trim     wall-coloured fringe on hair edges: only ever removes (stage 2 'tr'/'left')
"""
import io
import json

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull

MARGIN = 200          # context around a circle: wall estimate needs ~90 px, blur sigma 28 needs ~3 sigma
MODES = ('rebuild', 'key', 'trim')


# ---------------------------------------------------------------- helpers
def _blur(a, sigma):
    return ndi.gaussian_filter(a, sigma, mode='mirror')       # mirror == cv2 BORDER_REFLECT_101


def _hull_mask(points, h, w, ox, oy):
    pts = np.asarray(points, np.float64)
    if len(pts) < 3:
        raise ValueError('a circle needs at least 3 points')
    hull = pts[ConvexHull(pts).vertices] - [ox, oy]
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in hull], fill=1)
    return np.asarray(im, bool)


def _grow(mask, px):
    return ndi.distance_transform_edt(~mask) <= px


def _nearest_colour(o, core):
    if not core.any():
        return o
    idx = ndi.distance_transform_edt(~core, return_distances=False, return_indices=True)
    return o[idx[0], idx[1]]


def _soft_weight(hm):
    wgt = _blur(hm.astype(np.float32), 3)
    return np.where(ndi.binary_erosion(hm, iterations=6), 1.0, wgt).astype(np.float32)


# ---------------------------------------------------------------- per-mode alpha
def _alpha_wall(o, a, hm):
    """'rebuild': alpha = how far each photo pixel is from the local wall colour."""
    wall = a < 0.01
    near = _grow(hm, 90) & wall
    if near.sum() < 50:
        near = wall
    if near.sum() < 50:
        raise ValueError('no removed background near the circle - circle the hair edge, not the middle of the subject')
    med = np.median(o[near], axis=0)
    wall &= np.linalg.norm(o - med, axis=-1) < 35
    w = wall.astype(np.float32)
    num = np.stack([_blur(o[..., c] * w, 28) for c in range(3)], -1)
    den = _blur(w, 28)[..., None] + 1e-6
    d = np.linalg.norm(o - num / den, axis=-1)
    return _blur(np.clip((d - 28) / (80 - 28), 0, 1).astype(np.float32), 0.6)


def _alpha_blue(o):
    """'key': strongly blue subject against non-blue wall."""
    sat = o[..., 2] - o[..., 0]
    return _blur(np.clip((sat - 22) / (62 - 22), 0, 1).astype(np.float32), 0.6)


def _rebuild_or_key(o, a, rgb, hm, mode):
    al = _alpha_wall(o, a, hm) if mode == 'rebuild' else _alpha_blue(o)
    solid = ndi.binary_erosion(a > 0.99, iterations=5)
    use = hm & ~solid
    wgt = np.where(use, _soft_weight(hm), 0).astype(np.float32)
    a_new = a * (1 - wgt) + al * wgt
    core = ((al > 0.97) & hm) | solid
    f = np.where(al[..., None] > 0.97, o, _nearest_colour(o, core))
    rgb_new = np.where(wgt[..., None] > 0, rgb * (1 - wgt[..., None]) + f * wgt[..., None], rgb)
    return a_new, rgb_new


def _trim(o, a, rgb, hm):
    oL = o @ np.array([0.299, 0.587, 0.114], np.float32)
    dist_bg = ndi.distance_transform_edt(~(a < 0.02))
    skin = (o[..., 0] - o[..., 2]) > 24
    use = hm & (dist_bg <= 16) & (a > 0.0) & ~skin
    sel = hm & (a < 0.01) & (oL > 120)
    Lw = np.median(oL[sel]) if sel.any() else 195.0
    al = _blur(np.clip((Lw - oL) / (Lw - 50.0), 0, 1).astype(np.float32), 0.5)
    core = (a > 0.97) & (oL < 85) & ~skin
    hairc = _nearest_colour(o, core)
    wgt = _soft_weight(hm)
    na = np.minimum(a, al)                                    # only ever removes wall-coloured bits
    a_new = np.where(use, a * (1 - wgt) + na * wgt, a)
    f = np.where(((oL < 85) & (al > 0.9))[..., None], o, hairc)
    rgb_new = np.where(use[..., None] & (a_new[..., None] > 0), rgb * (1 - wgt[..., None]) + f * wgt[..., None], rgb)
    return a_new, rgb_new


# ---------------------------------------------------------------- cleanup inside the edited circle only
def _drop_small_specks(a, hm):
    lab, n = ndi.label(a > 0.03)
    if n:
        small = np.bincount(lab.ravel(), minlength=n + 1) < 300
        small[0] = False
        a[small[lab] & hm] = 0
    return a


def _cleanup(o, a, rgb, hm):
    m = a > 0.5
    holes = ndi.binary_fill_holes(m) & ~m & hm
    hl, hn = ndi.label(holes)
    if hn:
        small = np.bincount(hl.ravel(), minlength=hn + 1) < 4000
        small[0] = False
        c = small[hl]
        a[c] = 1.0
        rgb[c] = o[c]
    fix2 = (hm & (a > 0) & (a < 0.97)
            & ndi.binary_erosion(ndi.binary_dilation(a > 0.97, iterations=4), iterations=4)
            & ~ndi.binary_dilation(a < 0.02, iterations=2))
    a[fix2] = 1.0
    rgb[fix2] = o[fix2]
    deep = hm & (a < 0.999) & (ndi.distance_transform_edt(a > 0.02) > 7)
    a[deep] = 1.0
    rgb[deep] = o[deep]
    return a, rgb


# ---------------------------------------------------------------- public API
def fix(cutout_png, original_img, regions_json):
    regions = json.loads(regions_json) if isinstance(regions_json, (str, bytes)) else regions_json
    cut = np.asarray(Image.open(io.BytesIO(bytes(cutout_png))).convert('RGBA'))
    H, W = cut.shape[:2]
    orig = Image.open(io.BytesIO(bytes(original_img))).convert('RGB')
    if orig.size != (W, H):
        orig = orig.resize((W, H), Image.LANCZOS)
    O = np.asarray(orig, np.float32)
    A = cut[..., 3].astype(np.float32) / 255.0
    RGB = cut[..., :3].astype(np.float32)

    for r in regions:
        mode = r.get('mode')
        if mode not in MODES:
            raise ValueError('unknown mode: %r' % (mode,))
        pts = np.asarray(r['points'], np.float64)
        x0 = max(0, int(pts[:, 0].min()) - MARGIN)
        y0 = max(0, int(pts[:, 1].min()) - MARGIN)
        x1 = min(W, int(pts[:, 0].max()) + MARGIN + 1)
        y1 = min(H, int(pts[:, 1].max()) + MARGIN + 1)
        sl = (slice(y0, y1), slice(x0, x1))
        o, a, rgb = O[sl], A[sl].copy(), RGB[sl].copy()
        hm = _grow(_hull_mask(pts, y1 - y0, x1 - x0, x0, y0), 2)

        if mode == 'trim':
            a, rgb = _trim(o, a, rgb, hm)
        else:
            a, rgb = _rebuild_or_key(o, a, rgb, hm, mode)
            a, rgb = _cleanup(o, a, rgb, hm)
        a = _drop_small_specks(a, hm)

        A[sl], RGB[sl] = a, rgb

    out = np.dstack([np.clip(RGB, 0, 255), np.clip(A, 0, 1) * 255]).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(out, 'RGBA').save(buf, 'PNG')
    return buf.getvalue()
