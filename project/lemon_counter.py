"""Unified Lemon Tree Image Processing and Counting Pipeline (DIP Chapters 2-7).

Implements a unified, parameter-driven Digital Image Processing (DIP) pipeline
grounded directly in `digital-image-processing-skill/scripts/dip_toolkit.py`:
  - Stage 1 (Ch. 2, 3, 5 & 6): Image Inspection & Full-Color Spatial Smoothing
    (`dip.inspect_image`, `dip.color_smooth`)
  - Stage 2 (Ch. 3 & 6): Geometric RGB-to-HSI Conversion & Power-Law Gamma
    Intensity Enhancement (`dip.rgb_to_hsi`, `dip.gamma_transform`)
  - Stage 3 (Ch. 6 & 7): Illumination-Invariant HSI Color Segmentation &
    Hysteresis Region Growing for Sunlit Glare (`dip.segment_hsi`,
    `scipy.ndimage.binary_propagation`)
  - Stage 4 (Ch. 2 & 7): Morphological Opening, Closing & Bounded Hole Filling
  - Stage 5 (Ch. 7): Per-Component Hierarchical Euclidean Distance Transform &
    Sobel Shadow-Crease Watershed Segmentation (`dip.edge_detect_gradient`)
  - Stage 6 (Ch. 2 & 7): Connected-Component Geometric Feature Filtering &
    Boundary Annotation

Parameters are loaded from `configs.json`, can be overridden via CLI flags, or
tuned interactively (`--interactive`).
"""

import argparse
import csv
import heapq
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from scipy import ndimage

# Import course Digital Image Processing toolkit (Chapters 2-7)
SKILL_SCRIPTS_DIR = Path(__file__).resolve().parent / "digital-image-processing-skill" / "scripts"
if str(SKILL_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_SCRIPTS_DIR))
import dip_toolkit as dip  # noqa: E402


STEP_FILENAMES = [
    "01_original.jpg",
    "02_preprocessed_blur.jpg",
    "03_hsv_mask.jpg",
    "04_lab_mask.jpg",
    "05_combined_color_mask.jpg",
    "06_morphological_mask.jpg",
    "07_distance_transform_peaks.jpg",
    "08_watershed_segments.jpg",
    "09_final_counted.jpg",
]


def ensure_odd(value: int, minimum: int = 1) -> int:
    """Return the nearest odd integer >= minimum."""
    val = max(minimum, int(value))
    return val if val % 2 == 1 else val + 1


def flood_from_peaks(
    sub_mask: np.ndarray,
    sub_dist: np.ndarray,
    peaks: List[Tuple[float, int, int]],
    y0: int,
    x0: int,
    base_id: int,
) -> np.ndarray:
    """Flood a single connected component's mask from peak seeds along -sub_dist."""
    sh, sw = sub_mask.shape
    sub_labels = np.zeros((sh, sw), dtype=np.int32)
    sub_labels[~sub_mask] = -1
    pq: List[Tuple[float, int, int, int]] = []

    for idx, (_, py, px) in enumerate(peaks):
        lid = base_id + idx
        ly, lx = py - y0, px - x0
        sub_labels[ly, lx] = lid
        heapq.heappush(pq, (-float(sub_dist[ly, lx]), ly, lx, lid))

    while pq:
        _, y, x, lid = heapq.heappop(pq)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < sh and 0 <= nx < sw and sub_labels[ny, nx] == 0:
                sub_labels[ny, nx] = lid
                heapq.heappush(pq, (-float(sub_dist[ny, nx]), ny, nx, lid))
    return sub_labels


def find_valid_peaks(
    sub_mask: np.ndarray,
    sub_dist: np.ndarray,
    y0: int,
    x0: int,
    min_peak_dist: int,
    min_dist_val: float,
    min_sub_area: int,
) -> List[Tuple[float, int, int]]:
    """Locate 9x9 2D local maxima inside a component and apply Euclidean NMS + shard pruning."""
    local_max = ndimage.maximum_filter(sub_dist, size=9)
    p_mask = (sub_dist == local_max) & (sub_dist >= min_dist_val) & sub_mask
    pys, pxs = np.where(p_mask)

    candidates = sorted(
        [(float(sub_dist[py, px]), int(py + y0), int(px + x0)) for py, px in zip(pys, pxs)],
        reverse=True,
    )
    comp_peaks: List[Tuple[float, int, int]] = []
    min_d2 = float(min_peak_dist) ** 2
    for val, py, px in candidates:
        if all((py - ky) ** 2 + (px - kx) ** 2 >= min_d2 for _, ky, kx in comp_peaks):
            comp_peaks.append((val, py, px))

    while len(comp_peaks) > 1:
        sub_labels = flood_from_peaks(sub_mask, sub_dist, comp_peaks, y0, x0, 1)
        areas = [int((sub_labels == (i + 1)).sum()) for i in range(len(comp_peaks))]
        smallest_idx = int(np.argmin(areas))
        ref_shard = min(2800.0, float(sub_mask.sum()) / len(comp_peaks))
        req_area = max(min_sub_area, int(0.15 * ref_shard))
        if areas[smallest_idx] < req_area:
            comp_peaks.pop(smallest_idx)
        else:
            break
    return comp_peaks


def measure_mask_shape(mask_bool: np.ndarray) -> Tuple[float, float]:
    """Return (aspect_ratio, solidity) of the largest external contour in mask_bool."""
    sub_u8 = (mask_bool.astype(np.uint8)) * 255
    cnts, _ = cv2.findContours(sub_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return 1.0, 1.0
    cnt = max(cnts, key=cv2.contourArea)
    ca = float(cv2.contourArea(cnt))
    ha = float(cv2.contourArea(cv2.convexHull(cnt)))
    c_sol = ca / ha if ha > 0 else 1.0
    _, (rw, rh), _ = cv2.minAreaRect(cnt)
    c_asp = max(rw, rh) / max(min(rw, rh), 1e-5)
    return float(c_asp), float(c_sol)


def split_component_watershed(
    morph_mask: np.ndarray,
    I_u8: np.ndarray,
    min_peak_dist: int,
    min_dist_val: float,
    min_area: int,
    single_max_area: int = 3500,
    sobel_split_thresh: float = 85.0,
) -> Tuple[np.ndarray, int, np.ndarray, List[Tuple[int, int]]]:
    """Per-Component Two-Pass Euclidean Distance & Sobel Shadow-Crease Watershed.

    Pass 1: Single circular lemon silhouettes (aspect < 1.32, solidity >= 0.82,
            area < single_max_area) are preserved intact. Other components are
            segmented using the uncarved Euclidean distance transform (`dist_base`)
            with 9x9 local maxima, Euclidean NMS, and proportional shard pruning.
    Pass 2: Any post-Pass-1 sub-region that still has `sub_area >= single_max_area`
            and non-circular geometry (`sub_asp >= 1.25` or `sub_sol <= 0.86` or
            `sub_area >= 1.8 * single_max_area`) is refined using internal Sobel
            shadow-crease carving (`dip.edge_detect_gradient`).
    """
    num_cc, cc_labels = cv2.connectedComponents(morph_mask, connectivity=8)
    dist_full = cv2.distanceTransform(morph_mask, cv2.DIST_L2, 5)
    dist_base = cv2.GaussianBlur(dist_full, (5, 5), 0)

    I_blur = cv2.GaussianBlur(I_u8, (5, 5), 1.0)
    sobel_mag, _, _ = dip.edge_detect_gradient(I_blur, operator="sobel")
    internal_crease = (sobel_mag >= sobel_split_thresh) & (I_blur <= 185) & (dist_full >= 4.5)
    morph_carved = morph_mask.copy()
    morph_carved[internal_crease] = 0
    dist_carved = cv2.GaussianBlur(cv2.distanceTransform(morph_carved, cv2.DIST_L2, 5), (5, 5), 0)

    final_labels = np.zeros(morph_mask.shape, dtype=np.int32)
    all_peaks: List[Tuple[int, int]] = []
    next_id = 1
    min_sub_area = max(90, int(0.65 * min_area))

    for cid in range(1, num_cc):
        comp_mask = cc_labels == cid
        area = int(comp_mask.sum())
        if area == 0:
            continue

        ys, xs = np.where(comp_mask)
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        sub_mask = comp_mask[y0:y1, x0:x1]
        c_asp, c_sol = measure_mask_shape(sub_mask)
        sub_dist_base = dist_base[y0:y1, x0:x1] * sub_mask

        # Pass 1A: Single circular lemon silhouette -> keep as 1 region
        if (c_asp < 1.32 and c_sol >= 0.72 and area < single_max_area) or (
            c_asp < 1.15 and c_sol >= 0.72 and area < int(1.15 * single_max_area)
        ):
            final_labels[comp_mask] = next_id
            next_id += 1
            my, mx = np.unravel_index(np.argmax(sub_dist_base), sub_dist_base.shape)
            all_peaks.append((int(my + y0), int(mx + x0)))
            continue

        # Pass 1B: Uncarved Euclidean distance watershed
        comp_peaks = find_valid_peaks(
            sub_mask, sub_dist_base, y0, x0, min_peak_dist, min_dist_val, min_sub_area
        )
        if len(comp_peaks) <= 1:
            pass1_sub_masks = [(sub_mask, comp_peaks)]
        else:
            p1_labels = flood_from_peaks(sub_mask, sub_dist_base, comp_peaks, y0, x0, 1)
            pass1_sub_masks = []
            for idx, pk in enumerate(comp_peaks):
                sm = p1_labels == (idx + 1)
                if sm.any():
                    pass1_sub_masks.append((sm, [pk]))

        # Pass 2: Check each Pass-1 sub-region for remaining front-back/side-by-side overlaps
        for sm, pks in pass1_sub_masks:
            s_area = int(sm.sum())
            s_asp, s_sol = measure_mask_shape(sm)
            ys_s, xs_s = np.where(sm)
            bw_s = int(xs_s.max() - xs_s.min()) + 1
            bh_s = int(ys_s.max() - ys_s.min()) + 1
            b_asp = max(bw_s, bh_s) / max(min(bw_s, bh_s), 1e-5)
            if s_area >= single_max_area and (
                max(s_asp, b_asp) >= 1.25 or s_sol <= 0.82 or s_area >= int(1.8 * single_max_area)
            ):
                sub_dist_carved = dist_carved[y0:y1, x0:x1] * sm
                carved_min_sub = max(min_area, int(0.22 * s_area))
                carved_peaks = find_valid_peaks(
                    sm,
                    sub_dist_carved,
                    y0,
                    x0,
                    max(14, int(0.85 * min_peak_dist)),
                    min_dist_val * 0.72,
                    carved_min_sub,
                )
                if len(carved_peaks) >= 2:
                    p2_labels = flood_from_peaks(
                        sm, sub_dist_carved, carved_peaks, y0, x0, next_id
                    )
                    for _, py, px in carved_peaks:
                        all_peaks.append((py, px))
                    next_id += len(carved_peaks)
                    valid = p2_labels > 0
                    final_labels[y0:y1, x0:x1][valid] = p2_labels[valid]
                    continue

            # Keep Pass-1 sub-region intact
            final_labels[y0:y1, x0:x1][sm] = next_id
            next_id += 1
            if pks:
                all_peaks.append((pks[0][1], pks[0][2]))
            else:
                s_db = sub_dist_base * sm
                my, mx = np.unravel_index(np.argmax(s_db), s_db.shape)
                all_peaks.append((int(my + y0), int(mx + x0)))

    return final_labels, next_id - 1, dist_base, all_peaks


def recover_occluded_lobes(labels, intensity, single_max_area, min_area):
    """Find smaller fruit lobes outside the dominant round core of large regions.

    Keep the dominant uncarved distance peak as a seed. Secondary seeds must
    survive Sobel crease carving and lie outside that core, avoiding several
    seeds on the highlighted surface of a single fruit. No reference positions
    or expected counts are used here.
    """
    refined = labels.copy()
    next_id = int(labels.max()) + 1
    new_peaks = []
    for rid in range(1, next_id):
        ys, xs = np.where(labels == rid)
        if len(xs) <= single_max_area:
            continue
        y0, y1, x0, x1 = ys.min(), ys.max()+1, xs.min(), xs.max()+1
        mask = labels[y0:y1, x0:x1] == rid
        raw_dist = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5)
        dist = cv2.GaussianBlur(raw_dist, (5, 5), 0)
        py, px = np.unravel_index(np.argmax(dist), dist.shape)
        radius = float(dist[py, px])
        blurred = cv2.GaussianBlur(intensity[y0:y1, x0:x1], (5, 5), 1.0)
        sobel, _, _ = dip.edge_detect_gradient(blurred, operator="sobel")
        carved = mask.copy()
        carved[(sobel >= 110) & (blurred <= 185) & (raw_dist >= 4.5)] = False
        carved_dist = cv2.GaussianBlur(
            cv2.distanceTransform(carved.astype(np.uint8), cv2.DIST_L2, 5), (5, 5), 0
        )
        yy, xx = np.indices(mask.shape)
        secondary = (mask & (carved_dist == ndimage.maximum_filter(carved_dist, size=9))
                     & (carved_dist >= max(4.5, 0.25 * radius))
                     & ((yy-py)**2 + (xx-px)**2 > (1.2 * radius)**2))
        cy, cx = np.where(secondary)
        seeds = [(float(carved_dist[py, px]), int(py+y0), int(px+x0))]
        for value, sy, sx in sorted(
            [(float(carved_dist[y, x]), int(y+y0), int(x+x0)) for y, x in zip(cy, cx)],
            reverse=True,
        ):
            if all((sy-y)**2 + (sx-x)**2 >= max(10, radius*.6)**2 for _, y, x in seeds):
                seeds.append((value, sy, sx))
        if len(seeds) == 1:
            continue
        parts = flood_from_peaks(mask, carved_dist, seeds, int(y0), int(x0), 1)
        # Require credible, compact secondary regions. Invalid splits leave the
        # original region intact rather than dropping its pixels or adding counts.
        credible = True
        for k in range(2, len(seeds)+1):
            part = parts == k
            aspect, solidity = measure_mask_shape(part)
            if part.sum() < min_area or aspect > 2.0 or solidity < 0.70:
                credible = False
                break
        if not credible:
            continue
        target = refined[y0:y1, x0:x1]
        for k, (_, sy, sx) in enumerate(seeds[1:], 2):
            target[parts == k] = next_id
            next_id += 1
            new_peaks.append((sy, sx))
    return refined, next_id - 1, new_peaks


def mask_descriptors(mask):
    """Measure a candidate using its largest external contour."""
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    contour = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(contour)
    perimeter = cv2.arcLength(contour, True)
    hull_area = cv2.contourArea(cv2.convexHull(contour))
    x, y, w, h = cv2.boundingRect(contour)
    return (contour, 4*np.pi*area / max(perimeter**2, 1), area / max(hull_area, 1),
            (x, y, w, h), max(w, h) / max(min(w, h), 1))


def merge_leaf_split_fragments(
    seg_labels: np.ndarray,
    morph_mask: np.ndarray,
    num_regions: int,
    frag_gap: int = 0,
    frag_circ: float = 0.72,
    frag_fill: float = 0.65,
    frag_max: float = 1.15,
    ref_area: float = 2500.0,
    min_frag_area: int = 30,
) -> Tuple[np.ndarray, int]:
    """Ch. 7 Region Merging P(R_i U R_k): merge leaf/twig-bisected halves of the same lemon.

    Two nearby regions belonging to disjoint connected components of morph_mask and
    separated by <= frag_gap pixels are merged if and only if their combined convex hull
    satisfies single-lemon geometric homogeneity:
      1) hull_area <= frag_max * ref_area
      2) hull_circularity >= frag_circ
      3) (area_i + area_k) / hull_area >= frag_fill
    """
    if frag_gap <= 0 or num_regions <= 1:
        return seg_labels, num_regions

    _, morph_cc = cv2.connectedComponents(morph_mask, connectivity=8)
    labels = seg_labels.copy()
    ksize = ensure_odd(frag_gap * 2 + 3, minimum=3)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))

    changed = True
    while changed:
        changed = False
        active_ids = [int(r) for r in np.unique(labels) if r > 0]
        for rid1 in active_ids:
            m1 = np.uint8(labels == rid1)
            a1 = int(m1.sum())
            if a1 < min_frag_area:
                continue
            cc1_vals = np.unique(morph_cc[m1 > 0])
            d1 = cv2.dilate(m1, kernel)
            overlapping_ids = [
                int(r) for r in np.unique(labels[d1 > 0]) if r > rid1
            ]
            for rid2 in overlapping_ids:
                m2 = np.uint8(labels == rid2)
                a2 = int(m2.sum())
                if a2 < min_frag_area:
                    continue
                # Only merge fragments from disjoint morph components (never undo watershed splits)
                cc2_vals = np.unique(morph_cc[m2 > 0])
                if np.intersect1d(cc1_vals, cc2_vals).size > 0:
                    continue
                union_u8 = (m1 | m2) * 255
                cnts, _ = cv2.findContours(
                    union_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
                )
                if not cnts:
                    continue
                all_pts = np.vstack(cnts)
                hull = cv2.convexHull(all_pts)
                hull_area = float(cv2.contourArea(hull))
                if hull_area <= 0 or hull_area > frag_max * ref_area:
                    continue
                hull_perim = float(cv2.arcLength(hull, True))
                hull_circ = (
                    (4.0 * np.pi * hull_area / (hull_perim * hull_perim))
                    if hull_perim > 0
                    else 0.0
                )
                fill_ratio = float(a1 + a2) / hull_area
                if hull_circ >= frag_circ and fill_ratio >= frag_fill:
                    closed_u8 = cv2.morphologyEx(union_u8, cv2.MORPH_CLOSE, kernel)
                    hull_mask = np.zeros_like(union_u8)
                    cv2.drawContours(hull_mask, [hull], -1, 255, thickness=cv2.FILLED)
                    bridge = (closed_u8 > 0) & (hull_mask > 0) & ((labels == 0) | (labels == rid2))
                    labels[bridge] = rid1
                    labels[labels == rid2] = rid1
                    morph_cc[labels == rid1] = cc1_vals[0]
                    changed = True
                    break
            if changed:
                break

    # Relabel 1..K contiguously
    relabeled = np.zeros_like(labels)
    final_ids = [int(r) for r in np.unique(labels) if r > 0]
    for new_id, old_id in enumerate(final_ids, start=1):
        relabeled[labels == old_id] = new_id
    return relabeled, len(final_ids)


def colorize_segments(seg_labels: np.ndarray, num_regions: int) -> np.ndarray:
    """Generate a high-contrast color visualization for watershed segments."""
    h, w = seg_labels.shape
    vis = np.zeros((h, w, 3), dtype=np.uint8)
    rng = np.random.default_rng(42)
    palette = rng.integers(60, 255, size=(max(num_regions + 1, 2), 3), dtype=np.uint8)
    palette[0] = [0, 0, 0]
    for rid in range(1, num_regions + 1):
        vis[seg_labels == rid] = palette[rid]
    return vis


def build_pipeline_montage(steps: List[Tuple[str, np.ndarray]]) -> np.ndarray:
    """Arrange labeled intermediate step images into a clean 3x3 summary grid."""
    cols, rows = 3, 3
    tile_w, tile_h = 420, 280
    header_h = 34
    canvas = np.full(
        (rows * (tile_h + header_h), cols * tile_w, 3), 245, dtype=np.uint8
    )

    for idx, (title, img) in enumerate(steps[: cols * rows]):
        r, c = divmod(idx, cols)
        y_off = r * (tile_h + header_h)
        x_off = c * tile_w

        bgr_img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR) if img.ndim == 2 else img
        ih, iw = bgr_img.shape[:2]
        scale = min((tile_w - 16) / iw, (tile_h - 12) / ih)
        nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
        resized = cv2.resize(bgr_img, (nw, nh), interpolation=cv2.INTER_AREA)

        cv2.rectangle(
            canvas,
            (x_off + 4, y_off + 4),
            (x_off + tile_w - 4, y_off + header_h),
            (40, 50, 60),
            -1,
        )
        cv2.putText(
            canvas,
            title,
            (x_off + 12, y_off + 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.54,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

        px = x_off + (tile_w - nw) // 2
        py = y_off + header_h + (tile_h - nh) // 2
        canvas[py : py + nh, px : px + nw] = resized

    return canvas


def process_lemon_image(bgr: np.ndarray, params: Dict[str, Any]) -> Dict[str, Any]:
    """Run the 6-stage DIP lemon detection and counting pipeline using `dip_toolkit`."""
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    inspection = dip.inspect_image(rgb)

    # Stage 1 (Ch. 3, 5 & 6): Full-color spatial smoothing
    smooth_k = ensure_odd(params.get("smooth_k", 3), minimum=1)
    rgb_smooth = dip.color_smooth(rgb, size=smooth_k, hsi_intensity_only=False)
    bgr_smooth = cv2.cvtColor(rgb_smooth, cv2.COLOR_RGB2BGR)

    R = rgb_smooth[..., 0].astype(np.float64)
    G = rgb_smooth[..., 1].astype(np.float64)
    B = rgb_smooth[..., 2].astype(np.float64)

    # Stage 2 (Ch. 3 & 6): RGB -> HSI conversion & Power-Law Gamma on Intensity I
    hsi = dip.rgb_to_hsi(rgb_smooth)
    H_deg = hsi[..., 0] * 360.0
    S = hsi[..., 1]
    I_u8 = np.clip(np.round(hsi[..., 2] * 255.0), 0, 255).astype(np.uint8)
    I_gamma = dip.gamma_transform(I_u8, gamma=float(params["gamma"]))
    I_norm = I_gamma.astype(np.float64) / 255.0

    # Visualize HSI enhanced map (B=I_gamma, G=Saturation, R=Yellow Hue response)
    S_u8 = np.clip(np.round(S * 255.0), 0, 255).astype(np.uint8)
    hue_yellow = np.clip(1.0 - np.abs(H_deg - 38.0) / 35.0, 0.0, 1.0)
    H_vis_u8 = np.clip(np.round(hue_yellow * 255.0), 0, 255).astype(np.uint8)
    hsi_vis = cv2.merge([I_gamma, S_u8, H_vis_u8])

    # Stage 3 (Ch. 6 & 7): HSI Color Segmentation + Glare Hysteresis Region Growing
    hsi_mask_u8 = dip.segment_hsi(
        rgb_smooth,
        sat_frac_thresh=float(params["s_min"]),
        hue_range=(float(params["h_min_deg"]) / 360.0, float(params["h_max_deg"]) / 360.0),
    )
    chroma_gate = (
        (I_norm >= float(params["i_min"]))
        & (R - B >= float(params["rb_diff"]))
        & (G - B >= float(params["gb_diff"]))
        & (R >= G * float(params["rg_ratio"]))
    )
    strong_seeds = (hsi_mask_u8 > 0) & chroma_gate
    strong_mask_u8 = (strong_seeds * 255).astype(np.uint8)

    # Optional Ch. 6 & 7 Dual-Prototype Isolated High-Saturation Shadow Fruit Recovery
    s_shadow_min = float(params.get("s_shadow_min", 0.0))
    if s_shadow_min > 0.0:
        h_shadow_max = float(params.get("h_shadow_max_deg", 58.0))
        i_shadow_min = float(params.get("i_shadow_min", 0.16))
        rg_shadow = float(params.get("rg_shadow_ratio", 0.96))
        shadow_cand = (
            (H_deg >= float(params["h_min_deg"]))
            & (H_deg <= h_shadow_max)
            & (S >= s_shadow_min)
            & (I_norm >= i_shadow_min)
            & (R - B >= float(params["rb_diff"]))
            & (G - B >= float(params["gb_diff"]))
            & (R >= G * rg_shadow)
        )
        # Exclude halo only around large sunlit components (area >= min_area) so small cores can grow
        large_sunlit = np.zeros_like(strong_mask_u8)
        sun_cnts, _ = cv2.findContours(strong_mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for scnt in sun_cnts:
            if cv2.contourArea(scnt) >= float(params["min_area"]):
                cv2.drawContours(large_sunlit, [scnt], -1, 255, thickness=cv2.FILLED)
        k_excl = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        not_large_sunlit = cv2.bitwise_not(cv2.dilate(large_sunlit, k_excl)) > 0
        shadow_isolated = (((shadow_cand | strong_seeds) & not_large_sunlit) * 255).astype(np.uint8)
        k_sclose = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        shadow_isolated = cv2.morphologyEx(shadow_isolated, cv2.MORPH_CLOSE, k_sclose)
        s_cnts, _ = cv2.findContours(shadow_isolated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for sc in s_cnts:
            sa = float(cv2.contourArea(sc))
            if sa < float(params["min_area"]):
                continue
            sp = float(cv2.arcLength(sc, True))
            scirc = (4.0 * np.pi * sa / (sp * sp)) if sp > 0 else 0.0
            sha = float(cv2.contourArea(cv2.convexHull(sc)))
            ssol = (sa / sha) if sha > 0 else 0.0
            if scirc >= 0.42 and ssol >= 0.72:
                cv2.drawContours(strong_mask_u8, [sc], -1, 255, thickness=cv2.FILLED)
        strong_seeds = strong_mask_u8 > 0

    weak_glare = (
        (H_deg >= max(10.0, float(params["h_min_deg"]) - 8.0))
        & (H_deg <= min(72.0, float(params["h_max_deg"]) + 12.0))
        & (S >= float(params["s_glare_min"]))
        & (I_u8 >= 155)
        & (R >= 175)
        & (G >= 145)
        & (R >= G * 0.90)
        & (G - B >= 30.0)
    )
    grown_mask = ndimage.binary_propagation(
        strong_seeds,
        mask=(strong_seeds | weak_glare),
        structure=np.ones((3, 3), dtype=bool),
    )

    # Also detect spherical lime-green fruits (Ch. 6 HSI + Ch. 7 Distance-Shading Dome Correlation)
    green_fruit_mask = np.zeros_like(strong_mask_u8)
    if params.get("detect_green_fruit", True):
        green_cand = (
            (H_deg >= 75.0)
            & (H_deg <= 125.0)
            & (G - R >= 40.0)
            & (G - B >= 55.0)
            & (G >= 105.0)
        )
        gm = (green_cand * 255).astype(np.uint8)
        g_ko = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        g_kc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        gm = cv2.morphologyEx(gm, cv2.MORPH_OPEN, g_ko)
        gm = cv2.morphologyEx(gm, cv2.MORPH_CLOSE, g_kc)
        g_cnts, _ = cv2.findContours(gm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for gc in g_cnts:
            if cv2.contourArea(gc) < max(400, int(params["min_area"])):
                continue
            c_fill = np.zeros_like(gm)
            cv2.drawContours(c_fill, [gc], -1, 255, -1)
            cnt2, _ = cv2.findContours(c_fill, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not cnt2:
                continue
            c2 = cnt2[0]
            ca = float(cv2.contourArea(c2))
            ha = ca / max(float(cv2.contourArea(cv2.convexHull(c2))), 1.0)
            perim = float(cv2.arcLength(c2, True))
            circ = (4.0 * np.pi * ca / (perim * perim)) if perim > 0 else 0.0
            _, _, gw, gh = cv2.boundingRect(c2)
            asp = max(gw / float(gh), gh / float(gw)) if min(gw, gh) > 0 else 999.0
            dt = cv2.distanceTransform(c_fill, cv2.DIST_L2, 5)
            pts = c_fill > 0
            corr = float(np.corrcoef(dt[pts], G[pts])[0, 1]) if pts.sum() > 10 else 0.0
            if circ >= 0.65 and ha >= 0.90 and asp <= 1.35 and corr >= 0.40:
                grown_mask |= pts
                strong_mask_u8[pts] = 255
                green_fruit_mask[pts] = 255

    color_mask = (grown_mask * 255).astype(np.uint8)

    # Stage 4 (Ch. 2 & 7): Morphological Opening, Closing & Bounded Hole Filling
    morph = color_mask.copy()
    open_k = ensure_odd(params["open_k"], minimum=1)
    close_k = ensure_odd(params["close_k"], minimum=1)
    if open_k > 1:
        ko = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_k, open_k))
        morph = cv2.morphologyEx(morph, cv2.MORPH_OPEN, ko)
    if close_k > 1:
        kc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_k, close_k))
        morph = cv2.morphologyEx(morph, cv2.MORPH_CLOSE, kc)

    max_hole_parent = float(params.get("max_hole_fill_parent", 12000))
    cnts_all, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in cnts_all:
        if cv2.contourArea(cnt) <= max_hole_parent:
            cv2.drawContours(morph, [cnt], -1, 255, thickness=cv2.FILLED)

    # Stage 5 (Ch. 7): Per-Component Distance Transform, Sobel Crease Watershed & Region Merging
    seg_labels, num_regions, dist_map, peak_coords = split_component_watershed(
        morph,
        I_u8,
        int(params["min_peak_dist"]),
        float(params["min_dist_val"]),
        int(params["min_area"]),
        single_max_area=int(params.get("single_max_area", 3500)),
        sobel_split_thresh=float(params.get("sobel_split_thresh", 85.0)),
    )

    frag_gap = int(params.get("frag_gap", 0))
    if frag_gap > 0:
        seg_labels, num_regions = merge_leaf_split_fragments(
            seg_labels,
            morph,
            num_regions,
            frag_gap=frag_gap,
            frag_circ=float(params.get("frag_circ", 0.72)),
            frag_fill=float(params.get("frag_fill", 0.65)),
            frag_max=float(params.get("frag_max", 1.15)),
            ref_area=float(params.get("frag_ref_area", float(params.get("single_max_area", 3500)) * 0.85)),
            min_frag_area=max(25, int(params["min_area"]) // 4),
        )

    if params.get("recover_occluded_lobes", False):
        seg_labels, num_regions, lobe_peaks = recover_occluded_lobes(
            seg_labels, I_u8, int(params["single_max_area"]), int(params["min_area"])
        )
        peak_coords.extend(lobe_peaks)

    dist_vis = cv2.normalize(dist_map, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    dist_heatmap = cv2.applyColorMap(dist_vis, cv2.COLORMAP_JET)
    dist_heatmap[morph == 0] = 0
    for py, px in peak_coords:
        cv2.drawMarker(
            dist_heatmap, (px, py), (255, 255, 255), cv2.MARKER_CROSS, 11, 2, cv2.LINE_AA
        )

    ws_vis = colorize_segments(seg_labels, num_regions)

    # Stage 6 (Ch. 2 & 7): Connected-Component Geometric Filtering & Boundary Annotation
    annotated = bgr.copy()
    filter_vis = bgr.copy()
    detections: List[Dict[str, Any]] = []
    rejected_regions: List[Dict[str, Any]] = []
    n_yellow = 0
    n_green = 0
    instance_labels = np.zeros(seg_labels.shape, dtype=np.int32)

    region_ids = list(range(1, num_regions + 1))
    if params.get("number_top_to_bottom", False):
        centers = ndimage.center_of_mass(morph, seg_labels, region_ids)
        region_ids.sort(key=lambda rid: centers[rid-1])
    for rid in region_ids:
        rmask = np.uint8(seg_labels == rid)
        area = int(cv2.countNonZero(rmask))
        descriptors = mask_descriptors(rmask)
        if descriptors is None:
            continue
        c, circularity, solidity, (x, y, w, h), aspect = descriptors
        recovered_bright_fragment = False
        bright_min_area = int(params.get("bright_fragment_min_area", 0))
        small_shading_max = int(params.get("small_shading_max_area", 0))
        if (bright_min_area > 0 and area <= small_shading_max
                and solidity < float(params["min_solidity"])):
            # Separate a bright rind fragment from darker attached leaf pixels.
            # Recover one compact core per original region, avoiding duplicates.
            core = ((rmask > 0) & (I_u8 >= float(params.get("bright_fragment_intensity", 130)))).astype(np.uint8)
            core = cv2.morphologyEx(core, cv2.MORPH_CLOSE,
                                   cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
            core &= rmask
            n_core, core_labels, stats, _ = cv2.connectedComponentsWithStats(core)
            if n_core > 1:
                best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
                candidate = (core_labels == best).astype(np.uint8)
                desc = mask_descriptors(candidate)
                if desc is not None:
                    _, circ, sol, _, asp = desc
                    if candidate.sum() >= bright_min_area and circ >= .40 and sol >= .70 and asp <= 2.2:
                        rmask = candidate
                        area = int(rmask.sum())
                        c, circularity, solidity, (x, y, w, h), aspect = desc
                        recovered_bright_fragment = True

        shading_correlation = None
        shading_ok = True
        if small_shading_max > 0 and area <= small_shading_max:
            dt = cv2.distanceTransform(rmask, cv2.DIST_L2, 5)
            pixels = rmask > 0
            if np.std(dt[pixels]) > 1e-6 and np.std(I_u8[pixels]) > 1e-6:
                shading_correlation = float(np.corrcoef(dt[pixels], I_u8[pixels])[0, 1])
                shading_ok = shading_correlation >= float(params.get("small_shading_min_correlation", -.1))
            else:
                shading_ok = False

        size_ok = int(params["min_area"]) <= area <= int(params["max_area"])
        shape_ok = (
            circularity >= float(params["min_circularity"])
            and solidity >= float(params["min_solidity"])
            and aspect <= float(params["max_aspect"])
        )
        small_min_area = int(params.get("small_min_area", 0))
        small_ok = (
            small_min_area > 0
            and small_min_area <= area < int(params["min_area"])
            and circularity >= float(params.get("small_min_circularity", 0.45))
            and solidity >= float(params.get("small_min_solidity", 0.78))
            and aspect <= float(params.get("small_max_aspect", 2.0))
        )
        if not (((size_ok and shape_ok) or small_ok or recovered_bright_fragment) and shading_ok):
            cv2.drawContours(filter_vis, [c], -1, (0, 0, 255), 2, cv2.LINE_AA)
            rejected_regions.append(
                {
                    "bbox": [int(x), int(y), int(w), int(h)],
                    "area": area,
                    "circularity": round(circularity, 3),
                    "solidity": round(solidity, 3),
                    "aspect_ratio": round(aspect, 3),
                    "shading_correlation": shading_correlation,
                }
            )
            continue

        green_overlap = int(cv2.countNonZero((rmask > 0) & (green_fruit_mask > 0)))
        is_green = green_overlap >= int(0.5 * area)
        fruit_kind = "green" if is_green else "yellow"
        if is_green:
            n_green += 1
        else:
            n_yellow += 1

        fruit_id = len(detections) + 1
        instance_labels[rmask > 0] = fruit_id
        M = cv2.moments(c)
        cX = int(M["m10"] / M["m00"]) if M["m00"] != 0 else x + w // 2
        cY = int(M["m01"] / M["m00"]) if M["m00"] != 0 else y + h // 2

        # Draw on shape-filter diagnostic (blue = accepted yellow, magenta = accepted green)
        keep_color = (255, 0, 255) if is_green else (255, 120, 0)
        cv2.drawContours(filter_vis, [c], -1, keep_color, 2, cv2.LINE_AA)

        # Draw on final annotated output (green contour for yellow fruit, magenta for green fruit)
        contour_color = (255, 0, 255) if is_green else (0, 255, 0)
        contour_thick = 3 if is_green else 2
        label_str = f"{fruit_id}G" if is_green else str(fruit_id)
        cv2.drawContours(annotated, [c], -1, contour_color, contour_thick, cv2.LINE_AA)
        cv2.circle(annotated, (cX, cY), 3, (0, 0, 255), -1)
        label_pos = (max(4, cX - 8), max(16, cY - 6))
        cv2.putText(
            annotated,
            label_str,
            label_pos,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (255, 255, 255),
            3,
            cv2.LINE_AA,
        )
        cv2.putText(
            annotated,
            label_str,
            label_pos,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (180, 0, 180) if is_green else (0, 0, 255),
            1,
            cv2.LINE_AA,
        )

        detections.append(
            {
                "id": fruit_id,
                "label": label_str,
                "kind": fruit_kind,
                "centroid": [cX, cY],
                "bbox": [int(x), int(y), int(w), int(h)],
                "area": area,
                "circularity": round(circularity, 3),
                "solidity": round(solidity, 3),
                "aspect_ratio": round(aspect, 3),
                "shading_correlation": shading_correlation,
                "recovered_bright_fragment": recovered_bright_fragment,
            }
        )

    badge = (
        f"Count: {len(detections)} (Y:{n_yellow} G:{n_green})"
        if n_green > 0
        else f"Count: {len(detections)}"
    )
    cv2.putText(
        annotated, badge, (12, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 4, cv2.LINE_AA
    )
    cv2.putText(
        annotated, badge, (12, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2, cv2.LINE_AA
    )

    steps = [
        ("1. Original Image (Ch. 2)", bgr),
        ("2. Color Smoothing (Ch. 3, 5, 6)", bgr_smooth),
        ("3. HSI & Gamma Map (Ch. 3, 6)", hsi_vis),
        ("4. HSI Chromatic Seeds (Ch. 6)", strong_mask_u8),
        ("5. Glare Region Growing (Ch. 7)", color_mask),
        ("6. Morphology & Hole Fill (Ch. 7)", morph),
        ("7. Distance & Sobel Peaks (Ch. 7)", dist_heatmap),
        ("8. Per-Component Watershed (Ch. 7)", ws_vis),
        (f"9. Final Result ({badge})", annotated),
    ]
    montage = build_pipeline_montage(steps)

    return {
        "method": "dip_hsi_watershed",
        "inspection": inspection,
        "count": len(detections),
        "n_yellow": n_yellow,
        "n_green": n_green,
        "raw_peaks": len(peak_coords),
        "watershed_regions": num_regions,
        "n_rejected": len(rejected_regions),
        "detections": detections,
        "rejected_regions": rejected_regions,
        "steps": steps,
        "step_filenames": STEP_FILENAMES,
        "filter_vis": filter_vis,
        "green_fruit_mask": green_fruit_mask,
        "montage": montage,
        "annotated": annotated,
        "instance_labels": instance_labels,
    }


def save_outputs(
    image_path: Path,
    params: Dict[str, Any],
    result: Dict[str, Any],
    out_dir: Path,
    ground_truth: Optional[int] = None,
    default_count: Optional[int] = None,
) -> Tuple[Path, Dict[str, Any]]:
    """Save intermediate step images, montage, diagnostics, and metrics JSON for one image."""
    target_dir = out_dir / image_path.stem
    target_dir.mkdir(parents=True, exist_ok=True)

    for fname, (_, step_img) in zip(result["step_filenames"], result["steps"]):
        cv2.imwrite(str(target_dir / fname), step_img)

    cv2.imwrite(str(target_dir / "10_shape_filter_keep_reject.jpg"), result["filter_vis"])
    cv2.imwrite(str(target_dir / "11_green_fruit_mask.jpg"), result["green_fruit_mask"])
    cv2.imwrite(str(target_dir / "pipeline_montage.jpg"), result["montage"])

    metrics = {
        "image": image_path.name,
        "method": result["method"],
        "inspection": result["inspection"],
        "count": result["count"],
        "n_yellow": result["n_yellow"],
        "n_green": result["n_green"],
        "default_count": default_count,
        "ground_truth": ground_truth,
        "raw_peaks": result["raw_peaks"],
        "watershed_regions": result["watershed_regions"],
        "n_rejected": result["n_rejected"],
        "params": params,
        "detections": result["detections"],
    }
    with open(target_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return target_dir, metrics


def resolve_params(
    config_data: Dict[str, Any],
    image_name: Optional[str],
    preset: Optional[str],
    cli_args: argparse.Namespace,
) -> Tuple[Dict[str, Any], Optional[int]]:
    """Merge default config, optional image/preset config, and explicit CLI overrides."""
    params = dict(config_data.get("default", {}))
    params.pop("description", None)
    ground_truth = None

    images_cfg = config_data.get("images", {})
    if preset == "default":
        pass
    elif preset and preset in images_cfg:
        entry = images_cfg[preset]
        params.update(entry.get("params", {}))
        ground_truth = entry.get("ground_truth") if entry.get("ground_truth_verified") is True else None
    elif image_name and image_name in images_cfg:
        entry = images_cfg[image_name]
        params.update(entry.get("params", {}))
        ground_truth = entry.get("ground_truth") if entry.get("ground_truth_verified") is True else None

    override_keys = [
        "smooth_k",
        "gamma",
        "h_min_deg",
        "h_max_deg",
        "s_min",
        "s_glare_min",
        "i_min",
        "rb_diff",
        "gb_diff",
        "rg_ratio",
        "open_k",
        "close_k",
        "max_hole_fill_parent",
        "min_peak_dist",
        "min_dist_val",
        "single_max_area",
        "sobel_split_thresh",
        "min_area",
        "max_area",
        "min_circularity",
        "min_solidity",
        "max_aspect",
    ]
    for key in override_keys:
        val = getattr(cli_args, key, None)
        if val is not None:
            params[key] = val

    return params, ground_truth


def run_interactive_tuner(
    image_path: Path, initial_params: Dict[str, Any], out_dir: Path
) -> None:
    """Launch an OpenCV trackbar window for real-time interactive parameter tuning."""
    img = cv2.imread(str(image_path))
    if img is None:
        raise FileNotFoundError(f"Cannot read image: {image_path}")

    win_ctrl = "DIP Lemon Counter - Parameters (Press S to save, Q to quit)"
    win_view = "DIP Lemon Counter - Preview"
    cv2.namedWindow(win_ctrl, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_ctrl, 440, 560)
    cv2.namedWindow(win_view, cv2.WINDOW_NORMAL)

    sliders = [
        ("h_min_deg", int(initial_params["h_min_deg"]), 90),
        ("h_max_deg", int(initial_params["h_max_deg"]), 90),
        ("s_min_x100", int(initial_params["s_min"] * 100), 100),
        ("gamma_x100", int(initial_params["gamma"] * 100), 150),
        ("open_k", int(initial_params["open_k"]), 21),
        ("close_k", int(initial_params["close_k"]), 25),
        ("min_peak_dist", int(initial_params["min_peak_dist"]), 60),
        ("min_dist_val", int(initial_params["min_dist_val"]), 40),
        ("min_area", int(initial_params["min_area"]), 5000),
    ]
    for name, init_val, max_val in sliders:
        cv2.createTrackbar(
            name, win_ctrl, max(0, min(init_val, max_val)), max_val, lambda _: None
        )

    current_params = dict(initial_params)
    while True:
        current_params["h_min_deg"] = float(cv2.getTrackbarPos("h_min_deg", win_ctrl))
        current_params["h_max_deg"] = float(
            max(current_params["h_min_deg"] + 2.0, cv2.getTrackbarPos("h_max_deg", win_ctrl))
        )
        current_params["s_min"] = max(0.05, cv2.getTrackbarPos("s_min_x100", win_ctrl) / 100.0)
        current_params["gamma"] = max(0.20, cv2.getTrackbarPos("gamma_x100", win_ctrl) / 100.0)
        current_params["open_k"] = ensure_odd(cv2.getTrackbarPos("open_k", win_ctrl), 1)
        current_params["close_k"] = ensure_odd(cv2.getTrackbarPos("close_k", win_ctrl), 1)
        current_params["min_peak_dist"] = max(5, cv2.getTrackbarPos("min_peak_dist", win_ctrl))
        current_params["min_dist_val"] = float(max(2, cv2.getTrackbarPos("min_dist_val", win_ctrl)))
        current_params["min_area"] = max(20, cv2.getTrackbarPos("min_area", win_ctrl))

        res = process_lemon_image(img, current_params)
        cv2.imshow(win_view, res["annotated"])
        key = cv2.waitKey(150) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("s"):
            saved = save_outputs(image_path, current_params, res, out_dir)
            print(f"Saved tuned results to {saved} (Count={res['count']})")

    cv2.destroyAllWindows()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Count lemons in tree images using the DIP Chapters 2-7 pipeline."
    )
    parser.add_argument("--image", type=Path, help="Path to a single lemon tree image")
    parser.add_argument(
        "--all", action="store_true", help="Process all images listed in configs.json"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs.json"),
        help="Path to parameter configuration JSON file (default: configs.json)",
    )
    parser.add_argument(
        "--preset",
        type=str,
        default=None,
        help="Preset key from configs.json (or 'default')",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Directory for output step images (default: output)",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Open interactive OpenCV trackbar tuner",
    )

    # Optional CLI parameter overrides
    parser.add_argument("--smooth-k", type=int, default=None)
    parser.add_argument("--gamma", type=float, default=None)
    parser.add_argument("--h-min-deg", type=float, default=None)
    parser.add_argument("--h-max-deg", type=float, default=None)
    parser.add_argument("--s-min", type=float, default=None)
    parser.add_argument("--s-glare-min", type=float, default=None)
    parser.add_argument("--i-min", type=float, default=None)
    parser.add_argument("--rb-diff", type=float, default=None)
    parser.add_argument("--gb-diff", type=float, default=None)
    parser.add_argument("--rg-ratio", type=float, default=None)
    parser.add_argument("--open-k", type=int, default=None)
    parser.add_argument("--close-k", type=int, default=None)
    parser.add_argument("--max-hole-fill-parent", type=int, default=None)
    parser.add_argument("--min-peak-dist", type=int, default=None)
    parser.add_argument("--min-dist-val", type=float, default=None)
    parser.add_argument("--single-max-area", type=int, default=None)
    parser.add_argument("--sobel-split-thresh", type=float, default=None)
    parser.add_argument("--min-area", type=int, default=None)
    parser.add_argument("--max-area", type=int, default=None)
    parser.add_argument("--min-circularity", type=float, default=None)
    parser.add_argument("--min-solidity", type=float, default=None)
    parser.add_argument("--max-aspect", type=float, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    with open(args.config, "r", encoding="utf-8") as f:
        config_data = json.load(f)

    if args.interactive:
        if not args.image:
            raise ValueError("--interactive requires --image <path>")
        params, _ = resolve_params(config_data, args.image.name, args.preset, args)
        run_interactive_tuner(args.image, params, args.output_dir)
        return

    targets: List[Path] = []
    if args.all:
        base_dir = args.config.parent
        targets = [base_dir / name for name in config_data.get("images", {}).keys()]
    elif args.image:
        targets = [args.image]
    else:
        raise ValueError("Provide either --image <path> or --all")

    print(
        f"{'Method':18s} | {'Image':34s} | {'Yel':>4s} | {'Grn':>3s} | {'Total':>5s} | {'Def':>4s} | {'Ref':>4s} | Output Directory"
    )
    print("-" * 116)

    default_params = dict(config_data.get("default", {}))
    default_params.pop("description", None)
    summary_list: List[Dict[str, Any]] = []
    results_csv_rows: List[Dict[str, Any]] = []

    for img_path in targets:
        img = cv2.imread(str(img_path))
        if img is None:
            raise FileNotFoundError(f"Cannot load image: {img_path}")
        params, gt = resolve_params(config_data, img_path.name, args.preset, args)
        result = process_lemon_image(img, params)
        def_res = process_lemon_image(img, default_params)
        saved_dir, metrics = save_outputs(
            img_path,
            params,
            result,
            args.output_dir,
            ground_truth=gt,
            default_count=def_res["count"],
        )
        summary_list.append(metrics)
        gt_val = gt
        err = result["count"] - gt if gt is not None else None
        abs_err_pct = round(abs(err) / gt * 100.0, 2) if gt is not None and gt > 0 else None
        results_csv_rows.append(
            {
                "image": img_path.name,
                "yellow": result["n_yellow"],
                "green": result["n_green"],
                "detected": result["count"],
                "default_params_detected": def_res["count"],
                "ground_truth": gt_val,
                "error": err,
                "abs_error_pct": abs_err_pct,
                "watershed_regions": result["watershed_regions"],
                "rejected_regions": result["n_rejected"],
            }
        )
        gt_str = str(gt) if gt is not None else "-"
        print(
            f"{result['method']:18s} | {img_path.name:34s} | {result['n_yellow']:4d} | {result['n_green']:3d} | "
            f"{result['count']:5d} | {def_res['count']:4d} | {gt_str:>4s} | {saved_dir}"
        )

    if args.all and summary_list:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        with open(args.output_dir / "summary.json", "w", encoding="utf-8") as f:
            json.dump(summary_list, f, indent=2)

        # Export results.csv
        csv_fields = list(results_csv_rows[0].keys())
        with open(args.output_dir / "results.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=csv_fields)
            writer.writeheader()
            writer.writerows(results_csv_rows)

        # Export parameters.csv
        img_names = list(config_data.get("images", {}).keys())
        param_keys = [k for k in default_params.keys()]
        for entry in config_data.get("images", {}).values():
            param_keys.extend(k for k in entry.get("params", {}) if k not in param_keys)
        with open(args.output_dir / "parameters.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["parameter", "default"] + img_names)
            for pk in param_keys:
                row = [pk, default_params.get(pk)]
                for iname in img_names:
                    merged_p = dict(default_params)
                    merged_p.update(config_data["images"][iname].get("params", {}))
                    row.append(merged_p.get(pk))
                writer.writerow(row)


if __name__ == "__main__":
    main()
