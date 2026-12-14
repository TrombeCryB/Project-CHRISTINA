#!/usr/bin/env python3
"""
Project CHRISTINA — Semantic RGBA Layer Decomposition & Registration Pipeline
Produces:
  1. Shared HD Head & Face RGBA layers (1024x1024 native density -> mapped to 1664x2496 canvas)
     - face (occlusion-completed bald forehead + jawline)
     - neck (with collar overlap)
     - ear_l, ear_r (complete occlusion-completed ears)
     - nose
     - eyewhite_l, eyewhite_r (expanded sclera with cel shading)
     - irides_l, irides_r (complete circular violet-gray iris + pupil + highlights)
     - eyelash_l, eyelash_r (upper/lower lashes + lid crease)
     - eye_close_l, eye_close_r (clean anime closed-eye curves)
     - eyebrow_l, eyebrow_r (complete brows for PSD2Live SeeThroughLayers)
     - mouth_open, tooth_t, tooth_b, tongue, mouth_close (true oral cavity per PSD_LAYER_SPEC)
     - facedetail_blush, facedetail_gloom, facedetail_tears, facedetail_sweat
     - front_hair_shadow, front_hair_side_l, front_hair_side_r,
       front_hair_bangs_l, front_hair_bangs_center, front_hair_bangs_r
  2. Shared Multi-Segment Back Hair (1664x2496):
     - back_hair_base, back_hair_l, back_hair_r
  3. Per-Skin Semantic Body & Outfit Layers (1664x2496) for all 8 skins:
     - Skin_00_Default (true multi-part: jacket back, thighs, calves, boots, shorts,
       occlusion-completed white shirt, independent red tie, upper arms, forearms, hands,
       left/right khaki jacket panels)
     - Skin_01_LabCoat, Skin_02_Maid (with maid headband!), Skin_03_Swimsuit,
       Skin_04_Winter (with crimson scarf!), Skin_05_SERN, Skin_06_Pajamas, Skin_07_EveningDress
  4. 7 Toggleable Props (Dr Pepper, Flip Phone, Laptop, Notebook, Headphones,
     Divergence Meter 1.048596, Lab Flask)
  5. PSD2Live Layout Manifests (layout.json) for every skin + visual QC composites
     (on black, white, and checkerboard backgrounds).
"""

import os
import json
import math
import shutil
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = "/Users/trombe/kurisudesktoppet/Project_CHRISTINA"
REF_ORIG = "/Users/trombe/kurisudesktoppet/Kurisu_Live2D_Multi_Skin_8K/Original_PNG"
REF_8K = "/Users/trombe/kurisudesktoppet/Kurisu_Live2D_Multi_Skin_8K/8K_Upscaled"

CANVAS_W = 1664
CANVAS_H = 2496

# Sub-pixel matched HD Head rect on 1664x2496 canvas (corr = 0.9751)
HEAD_RECT = {
    "left": 551.50,
    "top": 121.25,
    "width": 558.08,
    "height": 558.08,
}


def ensure_dir(p):
    os.makedirs(p, exist_ok=True)
    return p


def load_rgb(path):
    return np.array(Image.open(path).convert("RGB"))


def save_rgba(arr, path):
    ensure_dir(os.path.dirname(path))
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(path, "PNG")


def chroma_green_to_rgba(rgb, flood_thresh=18.0, hole_thresh=30.0):
    """Studio chroma-green (#4AE57A) to clean straight-alpha RGBA with edge despill."""
    h, w, _ = rgb.shape
    f = rgb.astype(np.float32)
    # Sample background from 4 corners
    corners = np.concatenate([
        f[:12, :12].reshape(-1, 3),
        f[:12, -12:].reshape(-1, 3),
        f[-12:, :12].reshape(-1, 3),
        f[-12:, -12:].reshape(-1, 3),
    ], axis=0)
    bg = np.median(corners, axis=0)
    bg_gex = float(bg[1] - max(bg[0], bg[2]))

    gex = f[:, :, 1] - np.maximum(f[:, :, 0], f[:, :, 2])
    cand = (gex > flood_thresh).astype(np.uint8)

    # Flood-fill from outer border
    ff = cand.copy()
    mask_ff = np.zeros((h + 2, w + 2), np.uint8)
    for x in range(w):
        if ff[0, x] == 1:
            cv2.floodFill(ff, mask_ff, (x, 0), 2)
        if ff[h - 1, x] == 1:
            cv2.floodFill(ff, mask_ff, (x, h - 1), 2)
    for y in range(h):
        if ff[y, 0] == 1:
            cv2.floodFill(ff, mask_ff, (0, y), 2)
        if ff[y, w - 1] == 1:
            cv2.floodFill(ff, mask_ff, (w - 1, y), 2)

    bg_hard = (ff == 2)

    # Also capture enclosed pure green cutouts (between legs, between arms & torso, hair gaps)
    inner_green = ((gex > hole_thresh) & (~bg_hard)).astype(np.uint8)
    n_cc, labels, stats, _ = cv2.connectedComponentsWithStats(inner_green)
    for i in range(1, n_cc):
        if stats[i, cv2.CC_STAT_AREA] >= 12:
            bg_hard |= (labels == i)

    # Smooth alpha in 3px band around bg_hard
    dist_from_bg = cv2.distanceTransform((~bg_hard).astype(np.uint8), cv2.DIST_L2, 3)
    dist_into_bg = cv2.distanceTransform(bg_hard.astype(np.uint8), cv2.DIST_L2, 3)

    alpha = np.where(bg_hard, 0.0, 1.0).astype(np.float32)
    edge_band = (dist_from_bg <= 3.2) & (dist_into_bg <= 1.8)
    # Soft matte from green excess
    soft_a = np.clip(1.0 - (gex - 4.0) / max(bg_gex - 4.0, 20.0), 0.0, 1.0)
    alpha[edge_band] = soft_a[edge_band]
    alpha[bg_hard & (gex > bg_gex * 0.55)] = 0.0

    # Un-premultiply foreground color in semi-transparent boundary and despill green aggressively
    out_rgb = f.copy()
    semi = (alpha > 0.02) & (alpha < 0.99)
    for c in range(3):
        out_rgb[:, :, c] = np.where(
            semi,
            np.clip((f[:, :, c] - (1.0 - alpha) * bg[c]) / np.maximum(alpha, 0.14), 0.0, 255.0),
            out_rgb[:, :, c],
        )

    # Strong luminance-preserving green despill up to 8px from background (eliminates ALL olive fringe on chestnut hair tips!)
    near_edge = (dist_from_bg <= 8.5) | (alpha < 0.99)
    max_rb = np.maximum(out_rgb[:, :, 0], out_rgb[:, :, 2])
    avg_rb = 0.5 * (out_rgb[:, :, 0] + out_rgb[:, :, 2])
    # Suppress any green excess above max(R,B) strongly, and on warm chestnut/dark edges pull G slightly below R
    is_green_spill = near_edge & (out_rgb[:, :, 1] > max_rb - 2.0)
    out_rgb[:, :, 1] = np.where(is_green_spill, np.minimum(out_rgb[:, :, 1], np.minimum(max_rb, avg_rb + 12.0)), out_rgb[:, :, 1])
    # Tighten outer semi-transparent halo pixels that still carry noticeable green bias
    still_green = (dist_from_bg <= 3.0) & ((f[:, :, 1] - np.maximum(f[:, :, 0], f[:, :, 2])) > 12.0)
    alpha = np.where(still_green, alpha * 0.35, alpha)
    # Zero RGB where fully transparent
    out_rgb[alpha < 0.04] = 0.0
    alpha[alpha < 0.04] = 0.0

    rgba = np.dstack([out_rgb, alpha * 255.0])
    return np.clip(rgba, 0, 255).astype(np.uint8)


def white_bg_to_rgba(rgb, thresh=246, leg_gap_clean=True):
    """Clean white-background cutout with lower-leg gap & subtle drop-shadow removal."""
    h, w, _ = rgb.shape
    f = rgb.astype(np.float32)
    sat = np.max(f, axis=2) - np.min(f, axis=2)
    lum = 0.299 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.114 * f[:, :, 2]
    is_white = ((f[:, :, 0] >= thresh) & (f[:, :, 1] >= thresh) & (f[:, :, 2] >= thresh)).astype(np.uint8)
    ff = is_white.copy()
    mask_ff = np.zeros((h + 2, w + 2), np.uint8)
    for x in range(w):
        if ff[0, x] == 1:
            cv2.floodFill(ff, mask_ff, (x, 0), 2)
        if ff[h - 1, x] == 1:
            cv2.floodFill(ff, mask_ff, (x, h - 1), 2)
    for y in range(h):
        if ff[y, 0] == 1:
            cv2.floodFill(ff, mask_ff, (0, y), 2)
        if ff[y, w - 1] == 1:
            cv2.floodFill(ff, mask_ff, (w - 1, y), 2)
    bg_hard = (ff == 2)

    if leg_gap_clean:
        # Remove subtle light-gray floor shadow under boots (bottom 3.5% of crop)
        yy_l, xx_l = np.mgrid[0:h, 0:w]
        floor_sh = (yy_l >= int(h * 0.955)) & (lum > 188) & (sat < 16)
        bg_hard |= floor_sh
        # Remove ONLY the narrow vertical center gap strictly between the two legs (never touches outer white coat flaps or white sneakers!)
        inner_gap = (yy_l > int(h * 0.50)) & (yy_l < int(h * 0.95)) & (np.abs(xx_l - w * 0.5) < w * 0.085) & (lum > 218) & (sat < 14) & (~bg_hard)
        n_cc, labels, stats, _ = cv2.connectedComponentsWithStats(inner_gap.astype(np.uint8))
        for i in range(1, n_cc):
            if stats[i, cv2.CC_STAT_AREA] >= 18:
                bg_hard |= (labels == i)

    # Dilate bg_hard by 1px on purely bright halo pixels (lum > 225, sat < 18) to kill white fringe
    bg_dil = cv2.dilate(bg_hard.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    bg_hard |= (bg_dil & (lum > 224) & (sat < 18))

    dist = cv2.distanceTransform((~bg_hard).astype(np.uint8), cv2.DIST_L2, 3)
    alpha = np.where(bg_hard, 0.0, 1.0).astype(np.float32)
    edge = (dist > 0) & (dist <= 2.2) & (lum > 215) & (sat < 20)
    alpha[edge] = np.clip((252.0 - lum[edge]) / 42.0, 0.0, 1.0)
    out = np.dstack([f, alpha * 255.0])
    out[alpha < 0.03] = 0
    return np.clip(out, 0, 255).astype(np.uint8)


def feather_mask(mask_bool, radius=5):
    m = mask_bool.astype(np.float32)
    if radius <= 0:
        return m
    k = int(radius) * 2 + 1
    return cv2.GaussianBlur(m, (k, k), 0)


def apply_mask_rgba(rgba, mask_float):
    out = rgba.copy().astype(np.float32)
    out[:, :, 3] *= np.clip(mask_float, 0.0, 1.0)
    out[out[:, :, 3] < 2.0] = 0
    return np.clip(out, 0, 255).astype(np.uint8)


def upscale_rgba(rgba, dst_w, dst_h):
    """Premultiplied bicubic resize to avoid dark/colored ringing at alpha edges."""
    a = rgba[:, :, 3:4].astype(np.float32) / 255.0
    pm = rgba[:, :, :3].astype(np.float32) * a
    pm_up = cv2.resize(pm, (dst_w, dst_h), interpolation=cv2.INTER_CUBIC)
    a_up = cv2.resize(a[:, :, 0], (dst_w, dst_h), interpolation=cv2.INTER_CUBIC)
    a_up = np.clip(a_up, 0.0, 1.0)
    rgb_up = np.where(a_up[:, :, None] > 0.02, np.clip(pm_up / np.maximum(a_up[:, :, None], 0.02), 0, 255), 0)
    out = np.dstack([rgb_up, a_up * 255.0])
    out[a_up < 0.01] = 0
    return np.clip(out, 0, 255).astype(np.uint8)


def decompose_shared_hd_head():
    """Decompose the 1024x1024 Master HD Head into 24 crisp semantic Live2D RGBA layers."""
    out_dir = ensure_dir(f"{ROOT}/03_RGBA_Layers/head_shared")
    head_rgb = load_rgb(f"{ROOT}/01_Master_Artwork/Master_Head_HD.png")
    bald_rgb = load_rgb(f"{ROOT}/03_RGBA_Layers/plates/Plate_Head_BaldBlank_Face.png")
    fhair_rgb = load_rgb(f"{ROOT}/03_RGBA_Layers/plates/Plate_Head_FrontHair_Isolated.png")

    head_rgba = chroma_green_to_rgba(head_rgb)
    bald_rgba = chroma_green_to_rgba(bald_rgb)
    fhair_rgba = chroma_green_to_rgba(fhair_rgb)

    H, W = 1024, 1024
    yy, xx = np.mgrid[0:H, 0:W]

    # 1. Separate NECK, FACE, EAR_R (viewer-left), EAR_L (viewer-right), NOSE from bald_rgba
    # Detect chin apex (lowest skin pixel around x=512 above shirt collar)
    # In Plate_Head_BaldBlank_Face: head spans y=116..692, neck y=640..790, shirt collar starts around y=700
    # Collar/shirt is white-gray (B > R - 8 and lower saturation than warm skin R > B + 12)
    b_r = bald_rgba[:, :, 0].astype(np.float32)
    b_g = bald_rgba[:, :, 1].astype(np.float32)
    b_b = bald_rgba[:, :, 2].astype(np.float32)
    b_a = bald_rgba[:, :, 3].astype(np.float32) / 255.0

    # Find exact chin bottom point near center x=512 (look for dark jawline outline between y=650..715)
    center_strip = bald_rgba[640:725, 502:522, :3].mean(axis=(1, 2))
    chin_y = 640 + int(np.argmin(center_strip))
    print(f"[HD Head] Detected chin_y={chin_y}")

    # Build smooth anatomical jawline cutoff (V-shaped anime chin curve)
    # Jawline goes from (332, 540) -> (420, 628) -> (512, chin_y) -> (604, 628) -> (692, 540)
    jaw_pts = np.array([
        [0, 520], [295, 520], [340, 560], [415, 632], [512, chin_y + 4],
        [609, 632], [684, 560], [729, 520], [1024, 520]
    ], dtype=np.float32)
    jaw_y_at_x = np.interp(np.arange(W), jaw_pts[:, 0], jaw_pts[:, 1])
    above_jaw = yy <= jaw_y_at_x[None, :]

    # Pure skin-only NECK (ZERO shirt collar strokes so it fits bare Swimsuit/Pajamas/EveningDress AND collared shirts!)
    # Sample exact warm skin base & chin-shadow skin tones from upper neck in bald_rgba
    shadow_sample = np.median(bald_rgba[chin_y + 4:chin_y + 20, 488:536, :3].reshape(-1, 3), axis=0)
    skin_sample = np.median(bald_rgba[chin_y + 26:chin_y + 46, 485:539, :3].reshape(-1, 3), axis=0)
    # Keep real neck pixels ONLY strictly above shirt collar top (y <= 738) and warm skin (R > B + 10) or dark neck side lines
    neck_box = (yy >= chin_y - 42) & (yy <= 738) & (xx >= 440) & (xx <= 584)
    is_collar_cool = (b_b >= b_r - 12) & (b_r > 70)
    neck_skin = neck_box & (b_a > 0.1) & (~is_collar_cool)
    n_cc, lbl, st, _ = cv2.connectedComponentsWithStats(neck_skin.astype(np.uint8))
    best_neck = max(range(1, n_cc), key=lambda i: st[i, cv2.CC_STAT_AREA])
    neck_mask = (lbl == best_neck)
    neck_rgba = apply_mask_rgba(bald_rgba, feather_mask(neck_mask, 1))
    # Fill smooth neck cylinder top (behind chin) and soft lower skin fade (y=720..770) so bare-neck skins blend seamlessly!
    neck_col_w = 56.0 + np.clip((yy - 700.0) / 80.0, 0.0, 1.0) * 14.0
    neck_cyl = (yy >= chin_y - 44) & (yy <= 768) & (np.abs(xx - 512.0) <= neck_col_w)
    # Blend smoothly from shadow at chin_y down to pure skin_sample below chin_y+26, fading alpha softly at bottom y=735..768
    t_sh = np.clip((yy - (chin_y + 10.0)) / 24.0, 0.0, 1.0)
    t_bot = np.clip((768.0 - yy) / 34.0, 0.0, 1.0)
    t_side = np.clip((neck_col_w - np.abs(xx - 512.0)) / 4.0, 0.0, 1.0)
    fill_a = np.where(neck_cyl, t_bot * t_side * 255.0, 0.0)
    for c in range(3):
        fill_col = shadow_sample[c] * (1.0 - t_sh) + skin_sample[c] * t_sh
        use_orig = (neck_rgba[:, :, 3] > 200) & (yy <= 730) & (yy >= chin_y + 2)
        neck_rgba[:, :, c] = np.where(use_orig, neck_rgba[:, :, c], np.clip(fill_col, 0, 255)).astype(np.uint8)
    neck_rgba[:, :, 3] = np.maximum(
        np.where((yy <= 730) & (yy >= chin_y + 2), neck_rgba[:, :, 3], 0),
        np.clip(fill_a, 0, 255).astype(np.uint8),
    )
    save_rgba(neck_rgba, f"{out_dir}/neck.png")

    # Detect ears on bald_rgba: ears protrude outside cheek contour around y=425..575!
    # Check x-extent of bald head at y=400 (temples) vs y=475 (ears)
    row_400 = np.where(b_a[400] > 0.5)[0]
    cheek_l_edge = int(row_400.min())  # viewer-left temple (~308)
    cheek_r_edge = int(row_400.max())  # viewer-right temple (~716)
    print(f"[HD Head] Temple edges: viewer-left={cheek_l_edge}, viewer-right={cheek_r_edge}")

    # Smooth cheek contour curves excluding protruding ears
    # Viewer-left cheek tapers from (cheek_l_edge, 400) -> (cheek_l_edge+22, 500) -> (cheek_l_edge+52, 565)
    ear_r_cut_x = np.interp(np.arange(H), [0, 395, 435, 500, 565, 620, 1024],
                            [cheek_l_edge - 15, cheek_l_edge, cheek_l_edge + 14, cheek_l_edge + 30, cheek_l_edge + 56, 400, 400])
    ear_l_cut_x = np.interp(np.arange(H), [0, 395, 435, 500, 565, 620, 1024],
                            [cheek_r_edge + 15, cheek_r_edge, cheek_r_edge - 14, cheek_r_edge - 30, cheek_r_edge - 56, 624, 624])

    # Ear R (viewer-left, character's right ear) with 22px inward overlap behind face
    ear_r_mask = (b_a > 0.05) & (yy >= 415) & (yy <= 585) & (xx <= ear_r_cut_x[:, None] + 22)
    ear_l_mask = (b_a > 0.05) & (yy >= 415) & (yy <= 585) & (xx >= ear_l_cut_x[:, None] - 22)
    save_rgba(apply_mask_rgba(bald_rgba, feather_mask(ear_r_mask, 1)), f"{out_dir}/ear_r.png")
    save_rgba(apply_mask_rgba(bald_rgba, feather_mask(ear_l_mask, 1)), f"{out_dir}/ear_l.png")

    # Face mask: above jaw AND between ear cuts (complete bald cranium + forehead + cheeks + chin!)
    # Only cut ears in y=420..575 so bald top cranium stays intact
    in_ear_y = (yy >= 422) & (yy <= 578)
    face_region = above_jaw & (~(in_ear_y & (xx < ear_r_cut_x[:, None]))) & (~(in_ear_y & (xx > ear_l_cut_x[:, None])))
    face_rgba = apply_mask_rgba(bald_rgba, feather_mask(face_region, 1))

    # Extract NOSE from bald_rgba around x=495..530, y=525..575 (the delicate dark nose mark!)
    nose_roi = bald_rgba[520:575, 492:532].copy()
    skin_med = np.median(bald_rgba[520:575, 440:485, :3].reshape(-1, 3), axis=0)
    nose_dist = np.linalg.norm(nose_roi[:, :, :3].astype(np.float32) - skin_med[None, None, :], axis=2)
    nose_alpha = np.clip((nose_dist - 12.0) / 38.0, 0.0, 1.0)
    nose_full = np.zeros((H, W, 4), dtype=np.uint8)
    nose_full[520:575, 492:532, :3] = nose_roi[:, :, :3]
    nose_full[520:575, 492:532, 3] = np.clip(nose_alpha * 255.0, 0, 255).astype(np.uint8)
    save_rgba(nose_full, f"{out_dir}/nose.png")

    # Inpaint nose out of face_rgba cleanly so face has no duplicate nose!
    nose_inpaint_m = np.zeros((H, W), dtype=np.uint8)
    nose_inpaint_m[520:575, 492:532] = (nose_dist > 10.0).astype(np.uint8) * 255
    nose_inpaint_m = cv2.dilate(nose_inpaint_m, np.ones((7, 7), np.uint8))
    face_inpainted_bgr = cv2.inpaint(face_rgba[:, :, :3][:, :, ::-1], nose_inpaint_m, 5, cv2.INPAINT_TELEA)
    face_rgba[:, :, :3] = face_inpainted_bgr[:, :, ::-1]
    save_rgba(face_rgba, f"{out_dir}/face.png")

    # 2. PRECISION STEINS;GATE ANIME EYES (measured 1:1 against Master_Head_HD.png!)
    # Measured exact pixel geometry on 1024x1024 Master_Head_HD.png:
    #   R (viewer-left, char right): iris=(408.0, 458.5, r=30.0), upper lash peak y=432..443 (11.5px thick!),
    #     outer wing tip=(342, 446), inner corner=(452, 456), lower lid bottom y=488.5, brow y=405..412
    #   L (viewer-right, char left): iris=(613.5, 458.5, r=30.0), mirrored around center x=511
    fhair_bin = (fhair_rgba[:, :, 3] > 60)
    fhair_dil = cv2.dilate(fhair_bin.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0

    for side_tag, (icx_g, icy_g, sgn) in [("r", (408.0, 458.5, -1.0)), ("l", (613.5, 458.5, 1.0))]:
        # sgn = -1 means outer corner is to the LEFT (-x); sgn = +1 means outer corner is to the RIGHT (+x)
        # Draw at 2x supersampling (2048x2048) then downsample with LANCZOS for razor-smooth Steins;Gate anime ink!
        S = 2
        # Asymmetric outer/inner span matching Master_Head_HD: inner dx = -44*sgn, outer wing dx = +66*sgn
        def upper_arch(u):
            # u in [-1 (inner corner) .. +1 (outer wing)]
            dx_u = (u * 55.0 + 11.0) * sgn
            x = icx_g + dx_u
            # Peak arch center at u=-0.08 -> y=437.5; inner (u=-1) -> y=456; outer wing (u=+1) -> y=446.5
            if u < 0.0:
                y = 437.5 + 18.5 * (u ** 2)
            else:
                y = 437.5 + 9.2 * (u ** 1.85)
            return x, y

        def lower_arch(u):
            # Inner corner (u=-1): dx=-44*sgn, y=462; Bottom center (u=-0.05): y=488.5; Outer corner (u=+0.86): dx=+56*sgn, y=462
            dx_u = (u * 50.0 + 6.0) * sgn
            x = icx_g + dx_u
            y = 488.5 - 26.0 * (u ** 2)
            return x, y

        u_vals = np.linspace(-1.0, 1.0, 65)
        up_pts = [upper_arch(u) for u in u_vals]
        lo_pts = [lower_arch(u) for u in reversed(u_vals)]

        # 2a. EYEWHITE (tall luminous Steins;Gate aperture y=441..488.5 with subtle top lid shadow!)
        ew_poly = [(px * S, (py + 2.0) * S) for (px, py) in up_pts] + [(px * S, (py - 0.5) * S) for (px, py) in lo_pts]
        ew_mask_hi = Image.new("L", (W * S, H * S), 0)
        ImageDraw.Draw(ew_mask_hi).polygon(ew_poly, fill=255)
        ew_mask = np.array(ew_mask_hi.resize((W, H), Image.Resampling.LANCZOS)).astype(np.float32)
        ew_full = np.zeros((H, W, 4), dtype=np.float32)
        t_ey = np.clip((yy - 441.0) / 22.0, 0.0, 1.0)
        ew_full[:, :, 0] = 208.0 + (255.0 - 208.0) * t_ey
        ew_full[:, :, 1] = 206.0 + (255.0 - 206.0) * t_ey
        ew_full[:, :, 2] = 224.0 + (255.0 - 224.0) * t_ey
        ew_full[:, :, 3] = ew_mask
        save_rgba(ew_full, f"{out_dir}/eyewhite_{side_tag}.png")

        # 2b. FULL CIRCULAR VIOLET-GRAY IRIS centered pixel-perfectly at (icx_g, icy_g=458.5, r=30.0)
        ex0, ex1, ey0, ey1 = int(icx_g - 65), int(icx_g + 65), int(icy_g - 65), int(icy_g + 65)
        roi_h = head_rgb[ey0:ey1, ex0:ex1].astype(np.float32)
        roi_fh = fhair_dil[ey0:ey1, ex0:ex1]
        gy, gx = np.mgrid[0:ey1 - ey0, 0:ex1 - ex0].astype(np.float32)
        icx_l = icx_g - ex0
        icy_l = icy_g - ey0
        iris_rx, iris_ry = 30.2, 30.2
        dx = (gx - icx_l) / iris_rx
        dy = (gy - icy_l) / iris_ry
        r_norm = np.sqrt(dx * dx + dy * dy)

        # Authentic Steins;Gate Kurisu violet-periwinkle iris gradient (rich dark upper shadow -> luminous lavender lower arc)
        t_v = np.clip((dy + 0.85) / 1.75, 0.0, 1.0)
        base_r = 66 + (194 - 66) * (t_v ** 1.35)
        base_g = 62 + (190 - 62) * (t_v ** 1.35)
        base_b = 104 + (230 - 104) * (t_v ** 1.25)
        # Subtle concentric inner ring matching Master_Head_HD
        inner_ring = np.exp(-((r_norm - 0.56) / 0.09) ** 2) * np.clip((dy + 0.3) / 1.1, 0.0, 1.0)
        base_r = base_r * (1 - 0.16 * inner_ring) + 72 * (0.16 * inner_ring)
        base_g = base_g * (1 - 0.16 * inner_ring) + 68 * (0.16 * inner_ring)
        base_b = base_b * (1 - 0.16 * inner_ring) + 114 * (0.16 * inner_ring)
        # Crisp dark limbal outer ring
        limb = np.clip((r_norm - 0.83) / 0.14, 0.0, 1.0)
        base_r = base_r * (1 - 0.65 * limb) + 34 * (0.65 * limb)
        base_g = base_g * (1 - 0.65 * limb) + 30 * (0.65 * limb)
        base_b = base_b * (1 - 0.58 * limb) + 54 * (0.58 * limb)
        # Deep indigo-violet pupil center
        pupil = np.clip((0.38 - r_norm) / 0.12, 0.0, 1.0)
        base_r = base_r * (1 - 0.66 * pupil) + 42 * (0.66 * pupil)
        base_g = base_g * (1 - 0.66 * pupil) + 38 * (0.66 * pupil)
        base_b = base_b * (1 - 0.60 * pupil) + 70 * (0.60 * pupil)
        # Bright lower crescent glow
        cresc = np.exp(-((r_norm - 0.64) / 0.17) ** 2) * np.clip((dy - 0.10) / 0.55, 0.0, 1.0)
        base_r = np.clip(base_r + 48 * cresc, 0, 255)
        base_g = np.clip(base_g + 46 * cresc, 0, 255)
        base_b = np.clip(base_b + 54 * cresc, 0, 255)

        iris_rgb = np.dstack([base_r, base_g, base_b])
        lum = 0.299 * roi_h[:, :, 0] + 0.587 * roi_h[:, :, 1] + 0.114 * roi_h[:, :, 2]
        is_iris_real = (roi_h[:, :, 2] > roi_h[:, :, 0] + 5.0) & (lum > 40) & (lum < 238) & (~roi_fh)
        real_ok = (r_norm < 0.86) & (dy > -0.35) & (is_iris_real | ((lum > 225) & (r_norm < 0.72)))
        bw = cv2.GaussianBlur(real_ok.astype(np.float32), (5, 5), 0) * 0.88
        for c in range(3):
            iris_rgb[:, :, c] = iris_rgb[:, :, c] * (1.0 - bw) + roi_h[:, :, c] * bw

        # Iconic Master_Head_HD crisp circular center white dot + lower-left specular glint
        hl1 = np.clip(1.0 - (np.sqrt(((dx - 0.0) / 0.19) ** 2 + ((dy + 0.02) / 0.19) ** 2) - 0.58) / 0.30, 0.0, 1.0)
        hl2 = np.clip(1.0 - (np.sqrt(((dx + 0.42) / 0.18) ** 2 + ((dy - 0.46) / 0.16) ** 2) - 0.52) / 0.36, 0.0, 1.0)
        hl = np.clip(hl1 * 0.96 + hl2 * 0.90, 0.0, 1.0)
        for c in range(3):
            iris_rgb[:, :, c] = iris_rgb[:, :, c] * (1.0 - hl) + 255.0 * hl

        iris_alpha = np.clip((1.01 - r_norm) / 0.06, 0.0, 1.0) * 255.0
        iris_full = np.zeros((H, W, 4), dtype=np.uint8)
        iris_full[ey0:ey1, ex0:ex1, :3] = np.clip(iris_rgb, 0, 255).astype(np.uint8)
        iris_full[ey0:ey1, ex0:ex1, 3] = np.clip(iris_alpha, 0, 255).astype(np.uint8)
        save_rgba(iris_full, f"{out_dir}/irides_{side_tag}.png")

        # 2c. BOLD SILKY-SMOOTH STEINS;GATE EYELASH (11.5px rich black ink arch matching Master_Head_HD!)
        lash_hi = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lash_hi)
        top_outer = []
        top_inner = []
        for u in np.linspace(-1.02, 1.09, 75):
            px, py = upper_arch(u)
            # Bold Steins;Gate upper lash thickness: 11.8px along central-outer arch, crisp taper at inner/outer tips!
            t_span = max(0.0, min(1.0, (u + 1.02) / 2.11))
            thick = 2.0 + 10.2 * (math.sin(t_span * math.pi) ** 0.58)
            if u > 0.72:
                # Signature subtle sharp outer wing flick
                py -= (u - 0.72) * 8.5
            top_outer.append((px * S, (py - thick * 0.52) * S))
            top_inner.append((px * S, (py + thick * 0.50) * S))
        ld.polygon(top_outer + list(reversed(top_inner)), fill=(28, 20, 24, 255))

        # Two crisp tiny outer upper lash flicks matching Master_Head_HD!
        for u_f, flen, fang in [(0.74, 11.0, -0.78), (0.90, 9.5, -0.58)]:
            fx, fy = upper_arch(u_f)
            ex_f = fx + sgn * flen * math.cos(fang)
            ey_f = fy + flen * math.sin(fang)
            ld.line([(fx * S, (fy - 3.5) * S), (ex_f * S, ey_f * S)], fill=(32, 23, 28, 250), width=int(2.8 * S))

        # Bold outer corner downward return stroke (signature Steins;Gate eye frame!)
        ox_u, oy_u = upper_arch(0.96)
        ox_m, oy_m = upper_arch(0.84)
        ox_l, oy_l = lower_arch(0.84)
        ld.polygon([
            (ox_u * S, (oy_u - 2.0) * S),
            ((ox_u + sgn * 3.0) * S, (oy_u + 2.0) * S),
            ((ox_l + sgn * 2.0) * S, (oy_l + 2.0) * S),
            ((ox_l - sgn * 4.5) * S, (oy_l - 1.0) * S),
            ((ox_m - sgn * 2.0) * S, (oy_m + 3.0) * S),
        ], fill=(32, 23, 28, 255))

        # Clean delicate lower lash curve + two tiny outer lower lash dots/flicks
        lo_line = [(px * S, py * S) for (px, py) in [lower_arch(u) for u in np.linspace(-0.78, 0.86, 36)]]
        ld.line(lo_line, fill=(58, 46, 56, 215), width=int(2.2 * S), joint="curve")
        for u_lf in [0.68, 0.80]:
            lx, ly = lower_arch(u_lf)
            ld.line([(lx * S, (ly + 2.0) * S), ((lx + sgn * 3.5) * S, (ly + 6.0) * S)], fill=(54, 42, 52, 195), width=int(1.8 * S))

        # Delicate crisp upper eyelid fold crease sitting cleanly 8.5px above upper lash top!
        fold_pts = []
        for u in np.linspace(-0.80, 0.86, 33):
            fx, fy = upper_arch(u)
            fold_pts.append((fx * S, (fy - 13.5 - 1.2 * (1 - u * u)) * S))
        ld.line(fold_pts, fill=(88, 52, 48, 185), width=int(2.0 * S), joint="curve")

        lash_img = lash_hi.resize((W, H), Image.Resampling.LANCZOS)
        save_rgba(np.array(lash_img), f"{out_dir}/eyelash_{side_tag}.png")

        # 2d. SILKY-SMOOTH CLOSED EYE (matches exact eye width & bold graceful Steins;Gate wing!)
        ec_hi = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        ecd = ImageDraw.Draw(ec_hi)
        ec_top, ec_bot = [], []
        for u in np.linspace(-0.98, 1.06, 55):
            px = icx_g + sgn * (u * 54.0 + 10.0)
            py = 466.0 + 6.5 * (1.0 - u * u) - 6.5 * max(0.0, u - 0.66) * 3.0
            th = 2.0 + 6.2 * (math.sin(max(0.0, min(1.0, (u + 0.98) / 2.04)) * math.pi) ** 0.70)
            ec_top.append((px * S, (py - th * 0.5) * S))
            ec_bot.append((px * S, (py + th * 0.5) * S))
        ecd.polygon(ec_top + list(reversed(ec_bot)), fill=(30, 22, 26, 255))
        save_rgba(np.array(ec_hi.resize((W, H), Image.Resampling.LANCZOS)), f"{out_dir}/eye_close_{side_tag}.png")

        # 2e. SLEEK TAPERED STEINS;GATE EYEBROW (measured y=406..413, sharp chestnut-dark stroke!)
        eb_hi = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        ebd = ImageDraw.Draw(eb_hi)
        eb_top, eb_bot = [], []
        for u in np.linspace(-1.0, 1.0, 45):
            px = icx_g + sgn * (u * 54.0 + 10.0)
            # Clean confident Kurisu eyebrow curve matching Master_Head_HD top panel
            py = 407.0 - 4.2 * (1.0 - ((u - 0.12) ** 2)) + 2.8 * (-u)
            th = 1.4 + 3.0 * (math.sin(max(0.0, min(1.0, (u + 1.0) / 2.0)) * math.pi) ** 0.62)
            eb_top.append((px * S, (py - th * 0.5) * S))
            eb_bot.append((px * S, (py + th * 0.5) * S))
        ebd.polygon(eb_top + list(reversed(eb_bot)), fill=(74, 34, 28, 250))
        save_rgba(np.array(eb_hi.resize((W, H), Image.Resampling.LANCZOS)), f"{out_dir}/eyebrow_{side_tag}.png")
        print(f"[HD Head] Reconstructed Steins;Gate eye {side_tag}: center=({icx_g}, {icy_g})")

    # 3. MOUTH & ORAL CAVITY (centered on Kurisu's actual mouth cx=512, cy=610)
    mx, my = 512, 610
    # Mouth closed: extract from Master_Head_HD AND enhance into a crisp clean anime lip stroke so smile/frown deforms read clearly!
    m_roi_h = head_rgb[595:628, 475:549].astype(np.float32)
    m_roi_b = bald_rgb[595:628, 475:549].astype(np.float32)
    m_diff = np.linalg.norm(m_roi_h - m_roi_b, axis=2)
    m_alpha = np.clip((m_diff - 10.0) / 48.0, 0.0, 1.0)
    m_close_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(m_close_img)
    # Crisp neutral anime closed mouth line with slight subtle dip at center (authentic Kurisu calm lips)
    md.line([(486, 610), (502, 611), (512, 610), (522, 611), (538, 610)], fill=(92, 54, 60, 240), width=4, joint="curve")
    md.line([(500, 616), (524, 616)], fill=(196, 148, 146, 105), width=2)  # delicate lower lip shadow
    m_close = np.array(m_close_img.filter(ImageFilter.GaussianBlur(0.35)))
    # Blend extracted real mouth pixels into it
    ext_a = np.clip(m_alpha * 255.0, 0, 255).astype(np.uint8)
    m_close[595:628, 475:549, 3] = np.maximum(m_close[595:628, 475:549, 3], ext_a)
    save_rgba(m_close, f"{out_dir}/mouth_close.png")

    # Mouth open (rich anime speaking oral cavity + upper teeth + lower teeth + tongue per PSD_LAYER_SPEC)
    def draw_mouth_layers():
        # Mouth cavity polygon (rounded anime open mouth centered at mx=512, my=614, w=58, h=42)
        rx, ry_top, ry_bot = 30.0, 16.0, 26.0
        cy_m = 614.0
        poly = []
        for k in range(64):
            ang = 2.0 * math.pi * k / 64.0
            ca, sa = math.cos(ang), math.sin(ang)
            ry = ry_top if sa < 0 else ry_bot
            # Slightly flatter top lip, rounder bottom lip
            y_off = sa * ry * (0.88 if sa < 0 else 1.0)
            x_off = ca * rx * (1.0 - 0.12 * max(0.0, sa))
            poly.append((mx + x_off, cy_m + y_off))

        # 3a. mouth_open (dark burgundy oral cavity with crisp lip border)
        mo_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(mo_img)
        d.polygon(poly, fill=(108, 40, 52, 255), outline=(74, 34, 40, 255))
        # Subtle darker upper palate shadow
        d.ellipse([mx - 28, cy_m - 17, mx + 28, cy_m + 3], fill=(86, 30, 42, 255))
        # Clip cleanly to mouth polygon
        mask_mo = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask_mo).polygon(poly, fill=255)
        mo_arr = np.array(mo_img)
        mo_arr[:, :, 3] = np.minimum(mo_arr[:, :, 3], np.array(mask_mo))
        # Crisp lip outline on top
        d2 = ImageDraw.Draw(mo_img)
        d2.line(poly + [poly[0]], fill=(72, 34, 38, 255), width=2)
        mo_arr2 = np.array(mo_img)
        mo_arr[:, :, :3] = np.where(mo_arr2[:, :, 3:4] > 0, mo_arr2[:, :, :3], mo_arr[:, :, :3])
        mo_arr[:, :, 3] = np.maximum(mo_arr[:, :, 3], mo_arr2[:, :, 3])
        save_rgba(mo_arr, f"{out_dir}/mouth_open.png")

        # 3b. tooth_t (crisp flat-U white upper teeth row inside upper arch)
        tt_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dt = ImageDraw.Draw(tt_img)
        dt.rounded_rectangle([mx - 26, cy_m - 17, mx + 26, cy_m - 5], radius=5, fill=(252, 249, 248, 255))
        tt_arr = np.array(tt_img)
        tt_arr[:, :, 3] = np.minimum(tt_arr[:, :, 3], np.array(mask_mo))
        save_rgba(tt_arr, f"{out_dir}/tooth_t.png")

        # 3c. tooth_b (subtle lower teeth row along bottom lip)
        tb_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        db = ImageDraw.Draw(tb_img)
        db.rounded_rectangle([mx - 20, cy_m + 14, mx + 20, cy_m + 24], radius=4, fill=(244, 238, 238, 235))
        tb_arr = np.array(tb_img)
        tb_arr[:, :, 3] = np.minimum(tb_arr[:, :, 3], np.array(mask_mo))
        save_rgba(tb_arr, f"{out_dir}/tooth_b.png")

        # 3d. tongue (warm coral-pink anime tongue inside lower mouth cavity)
        tg_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(tg_img)
        dg.ellipse([mx - 23, cy_m + 2, mx + 23, cy_m + 28], fill=(214, 118, 128, 255))
        dg.ellipse([mx - 15, cy_m + 5, mx + 15, cy_m + 18], fill=(232, 146, 152, 255))
        tg_arr = np.array(tg_img)
        tg_arr[:, :, 3] = np.minimum(tg_arr[:, :, 3], np.array(mask_mo))
        save_rgba(tg_arr, f"{out_dir}/tongue.png")

    draw_mouth_layers()

    # 4. EXPRESSION DETAIL OVERLAYS (Blush, Gloom, Tears, Sweat)
    # 4a. Blush (native Live2D face-clipped blush layer -> ParamBlush toggle/opacity, NEVER protrudes outside face or over hair!)
    # Strictly clipped inside inner cheeks (eroded face alpha by 14px so it NEVER leaks past jawline!)
    face_eroded = cv2.erode(face_rgba[:, :, 3], np.ones((29, 29), np.uint8))
    blush = np.zeros((H, W, 4), dtype=np.float32)
    for bcx in [398, 626]:
        bcy = 526
        d2 = ((xx - bcx) / 48.0) ** 2 + ((yy - bcy) / 24.0) ** 2
        g = np.exp(-d2 * 1.65)
        blush[:, :, 0] = 246
        blush[:, :, 1] = 118
        blush[:, :, 2] = 136
        blush[:, :, 3] = np.maximum(blush[:, :, 3], g * 190.0)
    blush_img = Image.fromarray(np.clip(blush, 0, 255).astype(np.uint8), "RGBA")
    bd = ImageDraw.Draw(blush_img)
    for bcx in [398, 626]:
        for k in range(-2, 3):
            x0 = bcx + k * 12
            bd.line([(x0 + 4, 519), (x0 - 4, 533)], fill=(232, 86, 108, 155), width=2)
    blush_arr = np.array(blush_img)
    blush_arr[:, :, 3] = np.minimum(blush_arr[:, :, 3], face_eroded)
    save_rgba(blush_arr, f"{out_dir}/facedetail_blush.png")

    # 4b. Gloom (ParamGloom): upper forehead cool slate-indigo anime gloom shadow + vertical lines!
    gloom = np.zeros((H, W, 4), dtype=np.float32)
    t_g = np.clip((525.0 - yy) / 160.0, 0.0, 1.0)
    gloom[:, :, 0] = 44
    gloom[:, :, 1] = 46
    gloom[:, :, 2] = 82
    gloom[:, :, 3] = (t_g ** 1.35) * 165.0
    # Subtle vertical anime gloom hatch lines
    stripe = (np.sin(xx * 0.55) > 0.72).astype(np.float32) * (t_g ** 1.2) * 55.0
    gloom[:, :, 3] = np.clip(gloom[:, :, 3] + stripe, 0, 210)
    gloom_arr = np.clip(gloom, 0, 255).astype(np.uint8)
    gloom_arr[:, :, 3] = np.minimum(gloom_arr[:, :, 3], face_rgba[:, :, 3])
    save_rgba(gloom_arr, f"{out_dir}/facedetail_gloom.png")

    # 4c. Tears (toggleable ParamTears): glistening crystalline tears at lower eye corners + teardrop
    tears_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(tears_img)
    for tx, ty in [(364, 492), (656, 492)]:
        td.ellipse([tx - 11, ty - 6, tx + 11, ty + 8], fill=(185, 224, 255, 210), outline=(110, 155, 210, 190))
        td.ellipse([tx - 5, ty - 3, tx + 2, ty + 2], fill=(255, 255, 255, 240))
    # Falling glistening tear on left cheek
    td.polygon([(362, 502), (355, 522), (362, 534), (369, 522)], fill=(195, 232, 255, 215))
    td.ellipse([354, 516, 370, 536], fill=(195, 232, 255, 215), outline=(120, 165, 215, 190))
    td.ellipse([358, 520, 363, 527], fill=(255, 255, 255, 245))
    tears_img = tears_img.filter(ImageFilter.GaussianBlur(0.3))
    save_rgba(np.array(tears_img), f"{out_dir}/facedetail_tears.png")

    # 4d. Sweat (toggleable ParamSweat): classic anime sweat drop cleanly visible at right temple
    sweat_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sweat_img)
    sd.polygon([(666, 396), (653, 429), (679, 429)], fill=(205, 238, 255, 240))
    sd.ellipse([653, 417, 679, 446], fill=(205, 238, 255, 240), outline=(72, 118, 172, 225))
    sd.ellipse([659, 422, 666, 433], fill=(255, 255, 255, 250))
    save_rgba(np.array(sweat_img), f"{out_dir}/facedetail_sweat.png")

    # 5. MULTI-SEGMENT FRONT HAIR (from 1024x1024 isolated fhair_rgba!)
    # 5a. Front hair soft shadow on face (shifted 10px down, masked to face)
    sh_alpha = np.roll(fhair_rgba[:, :, 3], 12, axis=0)
    sh_alpha[:12, :] = 0
    sh_alpha = cv2.GaussianBlur(sh_alpha.astype(np.float32), (9, 9), 0) * 0.24
    sh_full = np.zeros((H, W, 4), dtype=np.uint8)
    sh_full[:, :, 0] = 165
    sh_full[:, :, 1] = 118
    sh_full[:, :, 2] = 112
    sh_full[:, :, 3] = np.minimum(sh_alpha, face_rgba[:, :, 3].astype(np.float32)).astype(np.uint8)
    save_rgba(sh_full, f"{out_dir}/front_hair_shadow.png")

    # 5b. ZERO-SEAM FRONT HAIR DECOMPOSITION!
    # Never split across temple highlights with 50%+50% alpha (which produces a 0.75 translucent seam!).
    # Instead:
    #   1) Taper the bottom of viewer-right side lock (which touches y=1023) gracefully into a pointed tip (no flat chop!)
    #   2) Keep front_hair_bangs 100% solid across crown + bangs + upper temple roots (down to y=500),
    #      and cut side locks cleanly below y=455 with 100% opaque tuck behind/over bangs so ZERO translucent gap can ever form!
    fhair_clean = fhair_rgba.copy()
    # Taper viewer-right side lock bottom (x > 580, y = 900..1023) smoothly to a crisp pointed tip around x=665, y=1012
    tip_region = (xx > 580) & (yy >= 885)
    t_tip = np.clip((yy - 885.0) / 128.0, 0.0, 1.0)
    # Allowed half-width narrows linearly from 52px at y=885 to 0px at y=1013 centered along lock spine x=672 - 14*t_tip
    spine_x = 672.0 - 14.0 * t_tip
    half_w = 54.0 * (1.0 - t_tip)
    tip_keep = np.clip((half_w - np.abs(xx - spine_x)) / 4.0, 0.0, 1.0)
    fhair_clean[:, :, 3] = np.where(tip_region, (fhair_clean[:, :, 3].astype(np.float32) * tip_keep), fhair_clean[:, :, 3]).astype(np.uint8)

    # Split hanging side locks cleanly BELOW the temple highlight (y >= 445), with generous solid overlap on bangs!
    side_r_w = ((xx < 368.0).astype(np.float32)) * np.clip((yy - 435.0) / 28.0, 0.0, 1.0)
    side_l_w = ((xx > 656.0).astype(np.float32)) * np.clip((yy - 435.0) / 28.0, 0.0, 1.0)
    # Bangs stays 100% OPAQUE everywhere above y=475 (overlapping side-lock roots solidly!) and fades out cleanly below y=475..505 on the outer side-locks!
    bangs_drop_r = ((xx < 368.0).astype(np.float32)) * np.clip((yy - 472.0) / 22.0, 0.0, 1.0)
    bangs_drop_l = ((xx > 656.0).astype(np.float32)) * np.clip((yy - 472.0) / 22.0, 0.0, 1.0)
    bangs_base_w = np.clip(1.0 - bangs_drop_r - bangs_drop_l, 0.0, 1.0)

    save_rgba(apply_mask_rgba(fhair_clean, side_r_w), f"{out_dir}/front_hair_side_r.png")
    save_rgba(apply_mask_rgba(fhair_clean, side_l_w), f"{out_dir}/front_hair_side_l.png")
    save_rgba(apply_mask_rgba(fhair_clean, bangs_base_w), f"{out_dir}/front_hair_bangs.png")

    print("[HD Head] Decomposed 23 semantic HD head layers cleanly!")


def decompose_shared_back_hair():
    """Decompose occlusion-completed back hair into multi-segment root + L/R flowing layers."""
    out_dir = ensure_dir(f"{ROOT}/03_RGBA_Layers/hair_back")
    bh_rgb = load_rgb(f"{ROOT}/03_RGBA_Layers/plates/Plate_BackHair_Isolated.png")
    bh_rgba_1x = chroma_green_to_rgba(bh_rgb)
    bh_rgba = upscale_rgba(bh_rgba_1x, CANVAS_W, CANVAS_H)

    yy, xx = np.mgrid[0:CANVAS_H, 0:CANVAS_W]
    # Centerline of Kurisu is x = 832 (exact midpoint of 1664)
    # Split into:
    # - back_hair_base: complete occlusion-completed upper/core back hair (y < 920 full, fading cleanly in lower wings)
    # - back_hair_r: viewer-left flowing long back hair (x < 855, y > 500, smooth overlap over base!)
    # - back_hair_l: viewer-right flowing long back hair (x > 809, y > 500, smooth overlap over base!)
    base_w = np.clip((960.0 - yy) / 180.0, 0.0, 1.0)
    # Keep solid center core down to tips so center never splits open
    center_core = np.clip(1.0 - np.abs(xx - 832.0) / 190.0, 0.0, 1.0)
    base_w = np.maximum(base_w, center_core)

    r_wing_w = np.clip((855.0 - xx) / 80.0, 0.0, 1.0) * np.clip((yy - 460.0) / 120.0, 0.0, 1.0)
    l_wing_w = np.clip((xx - 809.0) / 80.0, 0.0, 1.0) * np.clip((yy - 460.0) / 120.0, 0.0, 1.0)

    save_rgba(apply_mask_rgba(bh_rgba, base_w), f"{out_dir}/back_hair_base.png")
    save_rgba(apply_mask_rgba(bh_rgba, r_wing_w), f"{out_dir}/back_hair_r.png")
    save_rgba(apply_mask_rgba(bh_rgba, l_wing_w), f"{out_dir}/back_hair_l.png")
    print("[Back Hair] Decomposed into base + L/R flowing segments!")


def remove_head_and_backhair_for_body(body_rgba, skin_id):
    """Mask out head & old back-hair cleanly per skin so shared HD head + shared back hair fit with ZERO seams or outfit holes."""
    yy, xx = np.mgrid[0:CANVAS_H, 0:CANVAS_W]
    out = body_rgba.copy()
    cut_y = 472 if skin_id not in ("Skin_04_Winter", "Skin_07_EveningDress") else 468
    fade = np.clip((yy - (cut_y - 16)) / 24.0, 0.0, 1.0)
    out[:, :, 3] = (out[:, :, 3].astype(np.float32) * fade).astype(np.uint8)

    r = out[:, :, 0].astype(np.float32)
    g = out[:, :, 1].astype(np.float32)
    b = out[:, :, 2].astype(np.float32)
    a = out[:, :, 3] > 20

    if skin_id == "Skin_00_Default":
        # Protect white collar (x=742..922, y>=485) and ALL khaki jacket/sleeves (y>=590)!
        # Only remove stray green-edge/chestnut hair wisps sitting above shoulders beside collar (y < 592)
        collar_keep = (xx >= 742) & (xx <= 922) & (yy >= 485)
        wisp = a & (yy < 592) & (~collar_keep) & (
            ((g > r + 1) & (g > 35))
            | (np.abs(xx - 832) > 95)
        )
        out[cv2.dilate(wisp.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
        return out

    if skin_id in ("Skin_01_LabCoat", "Skin_02_Maid", "Skin_03_Swimsuit"):
        # Proven 10/10 clean chestnut back-hair removal for LabCoat, Maid, Swimsuit
        is_chestnut = (
            a & (yy < 1140)
            & (r >= 52) & (r <= 178) & (g >= 22) & (g <= 105) & (b >= 18) & (b <= 95)
            & ((r - g) >= 18) & ((r - b) >= 20) & ((g - b) >= -10) & ((g - b) <= 32)
        )
        if skin_id in ("Skin_01_LabCoat", "Skin_02_Maid"):
            is_chestnut &= ~((xx >= 775) & (xx <= 890) & (yy >= 500) & (yy <= 1080))
        if skin_id == "Skin_03_Swimsuit":
            is_chestnut &= ~((xx >= 665) & (xx <= 999) & (yy >= 600) & (yy <= 1150))
        n_cc, lbl, st, cent = cv2.connectedComponentsWithStats(is_chestnut.astype(np.uint8))
        erase = np.zeros((CANVAS_H, CANVAS_W), dtype=bool)
        for i in range(1, n_cc):
            cx_i, cy_i = cent[i]
            if st[i, cv2.CC_STAT_AREA] > 40 and (abs(cx_i - 832) > 135 or cy_i < 580):
                erase |= (lbl == i)
        out[cv2.dilate(erase.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
        return out

    if skin_id == "Skin_04_Winter":
        # Protect crimson scarf (x=675..989, y>=492, red-dominant) + white shirt + ALL tan jacket sleeves (y>=605)!
        # Remove ALL blurry chestnut back-hair beside neck/scarf above jacket shoulders (y < 640)
        is_scarf = (xx >= 675) & (xx <= 989) & (yy >= 492) & ((r - g) > 35) & ((r - b) > 35)
        is_white_shirt = (r > 175) & (g > 170) & (b > 170)
        is_tan_jacket = (yy >= 595) & (r > 145) & (g > 110) & (b > 80)
        old_hair = a & (yy < 650) & (~is_scarf) & (~is_white_shirt) & (~is_tan_jacket) & ((np.abs(xx - 832) > 76) | (yy < 515))
        # Also remove outer dark-brown hair sliver behind tan sleeves (y < 740, brown-chestnut)
        old_hair |= a & (yy < 740) & (np.abs(xx - 832) > 155) & (r < 142) & (g < 92) & (b < 82) & ((r - g) > 16)
        out[cv2.dilate(old_hair.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0] = 0
        return out

    if skin_id == "Skin_05_SERN":
        # Protect white shirt/collar, bare peach shoulders, AND ALL crimson-lined black tactical jacket/straps (y>=600)!
        # Remove ONLY old hair strictly above the crimson jacket shoulders (y < 612) outside shirt collar & bare shoulders
        is_white = (r > 165) & (g > 162) & (b > 168)
        is_skin = (r > 185) & (g > 148) & (b > 135) & ((r - b) > 12)
        is_crimson_lapel = (yy >= 595) & ((r - g) > 42) & (np.abs(xx - 832) > 130)
        old_hair = a & (yy < 620) & (~is_white) & (~is_skin) & (~is_crimson_lapel) & ((np.abs(xx - 832) > 78) | (yy < 505))
        # Keep crimson tie center strictly intact
        old_hair &= ~((xx >= 795) & (xx <= 869) & (yy >= 530))
        out[cv2.dilate(old_hair.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
        return out

    if skin_id == "Skin_06_Pajamas":
        # Protect bare collarbone skin & cream pajamas; cleanly inpaint the narrow original side-hair lock lying across right pajama chest!
        is_skin = (r > 195) & (g > 162) & (b > 145)
        is_pajama = (r > 168) & (g > 152) & (b > 142) & ((r - b) < 42)
        old_hair_top = a & (yy < 602) & (~is_skin) & (~is_pajama) & ((np.abs(xx - 832) > 72) | (yy < 525))
        out[cv2.dilate(old_hair_top.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
        # Also cleanly remove outer chestnut back hair outside arms (|x-832| > 205, y < 1150)
        outer_hair = a & (yy < 1150) & (np.abs(xx - 832) > 200) & (r < 175) & (g < 105) & ((r - g) > 18)
        out[cv2.dilate(outer_hair.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
        # Inpaint the thin vertical brown hair lock over the right pajama chest (x=885..990, y=585..940) cleanly into cream fabric!
        r2, g2, b2 = out[:, :, 0].astype(np.float32), out[:, :, 1].astype(np.float32), out[:, :, 2].astype(np.float32)
        chest_lock = (out[:, :, 3] > 20) & (yy >= 590) & (yy <= 940) & (xx >= 885) & (xx <= 995) & (r2 < 155) & (g2 < 95) & ((r2 - g2) > 16)
        if chest_lock.sum() > 20:
            inp_m = cv2.dilate(chest_lock.astype(np.uint8) * 255, np.ones((11, 11), np.uint8))
            inpainted = cv2.inpaint(out[:, :, :3][:, :, ::-1], inp_m, 9, cv2.INPAINT_TELEA)[:, :, ::-1]
            out[:, :, :3] = np.where(inp_m[:, :, None] > 0, inpainted, out[:, :, :3])
        return out

    if skin_id == "Skin_07_EveningDress":
        # Protect ENTIRE sheer burgundy halter-neck choker & wine gown (x=720..944, y>=500) + bare peach skin shoulders/arms!
        # Erase ONLY chestnut hair beside neck/above bare shoulders (y < 635) AND outer back-hair wings!
        is_skin = (r > 188) & (g > 152) & (b > 134)
        # Halter/choker V-trapezoid widening linearly from x=788..876 at y=505 to x=700..964 at y=690!
        t_h = np.clip((yy - 505.0) / 185.0, 0.0, 1.0)
        halter_hw = 48.0 + 88.0 * t_h
        is_halter_or_gown = (yy >= 505) & ((np.abs(xx - 832.0) <= halter_hw) | (yy >= 685))
        old_hair = a & (yy < 660) & (~is_skin) & (~is_halter_or_gown)
        # Outer back-hair wings outside bare arms (|x-832| > 185, y < 1150, chestnut)
        old_hair |= a & (yy < 1150) & (np.abs(xx - 832) > 185) & (~is_skin) & (r < 175) & (g < 105) & ((r - g) > 16)
        out[cv2.dilate(old_hair.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
        return out

    return out


def split_standard_body_parts(body_rgba, out_dir, skin_id, under_jacket_rgba=None, extra_top_mask=None):
    """
    Split a pixel-locked 1664x2496 full-body character RGBA into true semantic Live2D body parts:
      - legwear thigh_r/l, leg_r/l
      - footwear boot_r/l
      - bottomwear bottom
      - topwear torso (and tie/jacket if Skin_00_Default)
      - handwear upperarm_r/l, forearm_r/l, hand_r/l
    All adjacent joints carry 24-36px circular overlap padding so NO cracks open during motion!
    """
    ensure_dir(out_dir)
    yy, xx = np.mgrid[0:CANVAS_H, 0:CANVAS_W]
    cx = 832.0

    # Canonical skeleton joint coordinates on 1664x2496 canvas (measured on Master_Front_Default!)
    # Head top=148, chin=490, shoulder_y=600, elbow_y=940, wrist_y=1210, waist_y=1030, hip_y=1240, knee_y=1810, ankle_y=2140, foot_bottom=2434
    shoulder_y = 610.0
    elbow_y = 950.0
    wrist_y = 1215.0
    waist_y = 1040.0
    hip_y = 1265.0
    knee_y = 1810.0
    ankle_y = 2145.0

    # Arm separation diagonal line (true anatomical armpit -> waist gap -> outer hip, ZERO hand leak into thighs!)
    # Right arm (viewer-left): shoulder inner armpit (684, 650) -> elbow/waist (652, 950) -> wrist/hip (636, 1200) -> fingertips (630, 1480)
    # Left arm (viewer-right): symmetric around x = 832 -> 1664 - arm_sep_r_x
    arm_sep_r_x = np.interp(np.arange(CANVAS_H), [0, 560, 660, 940, 1180, 1480, 2496],
                            [695, 695, 682, 652, 636, 630, 630])
    if skin_id == "Skin_02_Maid":
        arm_sep_r_x = np.interp(np.arange(CANVAS_H), [0, 560, 660, 940, 1180, 1480, 2496],
                                [672, 672, 660, 628, 616, 610, 610])
    elif skin_id in ("Skin_01_LabCoat", "Skin_04_Winter", "Skin_05_SERN"):
        arm_sep_r_x = np.interp(np.arange(CANVAS_H), [0, 560, 660, 940, 1180, 1480, 2496],
                                [682, 682, 668, 638, 624, 618, 618])
    arm_sep_l_x = 1664.0 - arm_sep_r_x

    is_arm_r = (xx < arm_sep_r_x[:, None]) & (yy >= 540) & (yy <= 1485)
    is_arm_l = (xx > arm_sep_l_x[:, None]) & (yy >= 540) & (yy <= 1485)
    # Give arms generous 38px inward overlap across the shoulder ball (y=555..820) so rotating arms NEVER open a shoulder crack!
    shoulder_pad = np.clip((840.0 - yy) / 170.0, 0.0, 1.0) * 38.0
    arm_r_full = (xx < arm_sep_r_x[:, None] + shoulder_pad) & (yy >= 555) & (yy <= 1485)
    arm_l_full = (xx > arm_sep_l_x[:, None] - shoulder_pad) & (yy >= 555) & (yy <= 1485)
    # Torso shoulder-socket overlap extending 44px BEHIND upper arms (y=540..815) so ball-and-socket rotation is 100% seamless!
    torso_socket_pad = np.clip((820.0 - yy) / 140.0, 0.0, 1.0) * 44.0
    in_torso_excl_arms = (xx >= arm_sep_r_x[:, None] - torso_socket_pad) & (xx <= arm_sep_l_x[:, None] + torso_socket_pad)

    layers_created = []

    def add_layer(name, rgba_img, tags, group="body"):
        fname = f"{name}.png"
        save_rgba(rgba_img, f"{out_dir}/{fname}")
        layers_created.append({"name": name, "file": fname, "tags": tags, "group": group})

    # === SPECIAL RICH MULTI-LAYER DECOMPOSITION FOR SKIN_00_DEFAULT ===
    if skin_id == "Skin_00_Default" and under_jacket_rgba is not None:
        uj = remove_head_and_backhair_for_body(under_jacket_rgba, skin_id)
        full = remove_head_and_backhair_for_body(body_rgba, skin_id)

        diff_j = np.linalg.norm(full[:, :, :3].astype(np.float32) - uj[:, :, :3].astype(np.float32), axis=2)
        a_full = full[:, :, 3] > 20
        a_uj = uj[:, :, 3] > 20
        r_f, g_f, b_f = full[:, :, 0].astype(np.float32), full[:, :, 1].astype(np.float32), full[:, :, 2].astype(np.float32)
        is_khaki = (r_f > 115) & (r_f - b_f > 22) & (g_f - b_f > 10) & (r_f - g_f < 55)
        is_jacket_pix = a_full & (yy >= 600) & (yy <= 1520) & (
            (~a_uj) | ((diff_j > 28) & (is_khaki | (abs(xx - cx) > 130) | (yy > 1280)))
        )
        is_jacket_pix &= ~((yy > 1255) & (np.abs(xx - cx) > 250))
        jk_m = cv2.morphologyEx(is_jacket_pix.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        jk_m = cv2.morphologyEx(jk_m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        jk_m[480:1060, 725:939] = 0

        # Legs & Boots from uj: strictly inside hip/leg column (x=642..1022, ZERO hand bleed!) with generous upper-hip overlap!
        leg_col_r = (xx >= 642) & (xx < cx + 6)
        leg_col_l = (xx >= cx - 6) & (xx <= 1022)
        thigh_r_m = (yy >= hip_y - 78) & (yy <= knee_y + 38) & leg_col_r & (~is_arm_r)
        thigh_l_m = (yy >= hip_y - 78) & (yy <= knee_y + 38) & leg_col_l & (~is_arm_l)
        leg_r_m = (yy >= knee_y - 34) & (yy <= ankle_y + 36) & leg_col_r
        leg_l_m = (yy >= knee_y - 34) & (yy <= ankle_y + 36) & leg_col_l
        boot_r_m = (yy >= ankle_y - 22) & (xx < cx + 6)
        boot_l_m = (yy >= ankle_y - 22) & (xx >= cx - 6)

        add_layer("legwear thigh-r", apply_mask_rgba(uj, feather_mask(thigh_r_m, 2)), ["leg", "right"], "body/legs")
        add_layer("legwear thigh-l", apply_mask_rgba(uj, feather_mask(thigh_l_m, 2)), ["leg", "left"], "body/legs")
        add_layer("legwear leg-r", apply_mask_rgba(uj, feather_mask(leg_r_m, 2)), ["leg", "right"], "body/legs")
        add_layer("legwear leg-l", apply_mask_rgba(uj, feather_mask(leg_l_m, 2)), ["leg", "left"], "body/legs")
        add_layer("footwear boot-r", apply_mask_rgba(uj, feather_mask(boot_r_m, 1)), ["foot", "right"], "body/legs")
        add_layer("footwear boot-l", apply_mask_rgba(uj, feather_mask(boot_l_m, 1)), ["foot", "left"], "body/legs")

        # Bottomwear Shorts + Belt from uj (y=1010..1315, strictly inside hips x=642..1022 — ZERO hand bleed!)
        shorts_m = (yy >= waist_y - 22) & (yy <= hip_y + 48) & (xx >= 642) & (xx <= 1022) & (~is_arm_r) & (~is_arm_l)
        add_layer("bottomwear shorts", apply_mask_rgba(uj, feather_mask(shorts_m, 2)), ["bottom"], "body/outfit")

        # Separate RED TIE from white shirt in uj (for real independent tie physics!)
        r_u, g_u, b_u = uj[:, :, 0].astype(np.float32), uj[:, :, 1].astype(np.float32), uj[:, :, 2].astype(np.float32)
        tie_raw = (uj[:, :, 3] > 30) & (yy >= 540) & (yy <= 1055) & (xx >= 780) & (xx <= 885) & ((r_u - g_u) > 36) & ((r_u - b_u) > 36)
        tie_m = cv2.morphologyEx(tie_raw.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        tie_dil = cv2.dilate(tie_m, np.ones((5, 5), np.uint8))
        tie_rgba = apply_mask_rgba(uj, feather_mask(tie_dil > 0, 1))

        # Occlusion-completed WHITE SHIRT TORSO with generous 44px shoulder-socket tuck behind upper arms (ZERO armpit gap!)
        shirt_m = (yy >= 475) & (yy <= waist_y + 34) & in_torso_excl_arms & (xx >= 618) & (xx <= 1046)
        shirt_m &= ~((yy > 820) & ((xx < 668) | (xx > 996)))
        shirt_rgba = apply_mask_rgba(uj, feather_mask(shirt_m, 2))
        inpaint_tie_m = cv2.dilate(tie_m, np.ones((11, 11), np.uint8))
        inpaint_tie_m[:580, :] = 0
        shirt_inpainted_bgr = cv2.inpaint(shirt_rgba[:, :, :3][:, :, ::-1], inpaint_tie_m, 9, cv2.INPAINT_TELEA)
        shirt_rgba[:, :, :3] = shirt_inpainted_bgr[:, :, ::-1]

        add_layer("topwear shirt", shirt_rgba, ["top"], "body/outfit")
        add_layer("neckwear tie", tie_rgba, ["neck", "accessory"], "body/outfit")

        # Inner torso-hugging jacket flaps + lower hanging coat-tails (strictly separated from forearm/hand gap!)
        hem_sep_r_x = np.interp(np.arange(CANVAS_H), [0, 1100, 1200, 1310, 1520, 2496],
                                [638, 638, 582, 556, 556, 556])
        hem_sep_l_x = 1664.0 - hem_sep_r_x
        flap_r = (jk_m > 0) & (xx >= hem_sep_r_x[:, None]) & (xx < 748) & (yy >= 620) & (yy <= 1520)
        flap_l = (jk_m > 0) & (xx > 916) & (xx <= hem_sep_l_x[:, None]) & (yy >= 620) & (yy <= 1520)
        add_layer("topwear jacket-r", apply_mask_rgba(full, feather_mask(flap_r, 2)), ["top", "right"], "body/outfit")
        add_layer("topwear jacket-l", apply_mask_rgba(full, feather_mask(flap_l, 2)), ["top", "left"], "body/outfit")

        # Continuous single-mesh articulated ARMS (shoulder sleeve + elbow + forearm + hand — ZERO coat-tail bleed!)
        arm_r_full_def = (xx < np.minimum(arm_sep_r_x[:, None] + shoulder_pad, hem_sep_r_x[:, None] + 4.0)) & (yy >= 595) & (yy <= 1485) & a_full & (~flap_r)
        arm_l_full_def = (xx > np.maximum(arm_sep_l_x[:, None] - shoulder_pad, hem_sep_l_x[:, None] - 4.0)) & (yy >= 595) & (yy <= 1485) & a_full & (~flap_l)
        add_layer("handwear arm-r", apply_mask_rgba(full, feather_mask(arm_r_full_def, 2)), ["arm", "right"], "body/arms")
        add_layer("handwear arm-l", apply_mask_rgba(full, feather_mask(arm_l_full_def, 2)), ["arm", "left"], "body/arms")
        return layers_created

    # === STANDARD MULTI-PART DECOMPOSITION FOR SKINS 01..07 ===
    clean_body = remove_head_and_backhair_for_body(body_rgba, skin_id)

    # 1. Legs & Footwear (strictly inside leg column x=638..1026, ZERO hand bleed, generous upper-hip overlap!)
    leg_col_r = (xx >= 638) & (xx < cx + 6)
    leg_col_l = (xx >= cx - 6) & (xx <= 1026)
    if skin_id == "Skin_07_EveningDress":
        foot_r_m = (yy >= ankle_y + 10) & (xx < cx + 6)
        foot_l_m = (yy >= ankle_y + 10) & (xx >= cx - 6)
        add_layer("footwear shoe-r", apply_mask_rgba(clean_body, feather_mask(foot_r_m, 1)), ["foot", "right"], "body/legs")
        add_layer("footwear shoe-l", apply_mask_rgba(clean_body, feather_mask(foot_l_m, 1)), ["foot", "left"], "body/legs")
        skirt_m = (yy >= waist_y - 20) & (yy <= ankle_y + 45) & (~is_arm_r) & (~is_arm_l)
        add_layer("bottomwear dress-skirt", apply_mask_rgba(clean_body, feather_mask(skirt_m, 2)), ["bottom"], "body/outfit")
    else:
        thigh_start = hip_y - 75 if skin_id != "Skin_06_Pajamas" else waist_y + 30
        thigh_r_m = (yy >= thigh_start) & (yy <= knee_y + 38) & leg_col_r & (~is_arm_r)
        thigh_l_m = (yy >= thigh_start) & (yy <= knee_y + 38) & leg_col_l & (~is_arm_l)
        leg_r_m = (yy >= knee_y - 34) & (yy <= ankle_y + 38) & leg_col_r
        leg_l_m = (yy >= knee_y - 34) & (yy <= ankle_y + 38) & leg_col_l
        boot_r_m = (yy >= ankle_y - 20) & (xx < cx + 6)
        boot_l_m = (yy >= ankle_y - 20) & (xx >= cx - 6)

        add_layer("legwear thigh-r", apply_mask_rgba(clean_body, feather_mask(thigh_r_m, 2)), ["leg", "right"], "body/legs")
        add_layer("legwear thigh-l", apply_mask_rgba(clean_body, feather_mask(thigh_l_m, 2)), ["leg", "left"], "body/legs")
        add_layer("legwear leg-r", apply_mask_rgba(clean_body, feather_mask(leg_r_m, 2)), ["leg", "right"], "body/legs")
        add_layer("legwear leg-l", apply_mask_rgba(clean_body, feather_mask(leg_l_m, 2)), ["leg", "left"], "body/legs")
        add_layer("footwear shoe-r", apply_mask_rgba(clean_body, feather_mask(boot_r_m, 1)), ["foot", "right"], "body/legs")
        add_layer("footwear shoe-l", apply_mask_rgba(clean_body, feather_mask(boot_l_m, 1)), ["foot", "left"], "body/legs")

        bot_end = 1520 if skin_id == "Skin_02_Maid" else (1360 if skin_id == "Skin_01_LabCoat" else hip_y + 55)
        if skin_id == "Skin_01_LabCoat":
            skirt_m = (yy >= waist_y - 25) & (yy <= 1360) & (~is_arm_r) & (~is_arm_l)
            add_layer("bottomwear skirt", apply_mask_rgba(clean_body, feather_mask(skirt_m, 2)), ["bottom"], "body/outfit")
            coat_tail_r = (yy >= 1220) & (yy <= 2020) & (xx < 720) & (~is_arm_r)
            coat_tail_l = (yy >= 1220) & (yy <= 2020) & (xx > 944) & (~is_arm_l)
            add_layer("topwear labcoat-tail-r", apply_mask_rgba(clean_body, feather_mask(coat_tail_r, 2)), ["top", "right"], "body/outfit")
            add_layer("topwear labcoat-tail-l", apply_mask_rgba(clean_body, feather_mask(coat_tail_l, 2)), ["top", "left"], "body/outfit")
        else:
            bot_m = (yy >= waist_y - 24) & (yy <= bot_end) & (~is_arm_r) & (~is_arm_l)
            add_layer("bottomwear lower", apply_mask_rgba(clean_body, feather_mask(bot_m, 2)), ["bottom"], "body/outfit")

    # 2. Topwear torso (generous 44px shoulder-socket overlap tucked cleanly behind upper arms so arm lift NEVER splits!)
    torso_m = (yy >= 468) & (yy <= waist_y + 36) & in_torso_excl_arms
    torso_rgba = apply_mask_rgba(clean_body, feather_mask(torso_m, 2))
    add_layer("topwear torso", torso_rgba, ["top"], "body/outfit")

    # 3. Continuous single-mesh articulated Left & Right Arms (smooth skeleton_auto upperarm->forearm->hand skinning!)
    add_layer("handwear arm-r", apply_mask_rgba(clean_body, feather_mask(arm_r_full, 2)), ["arm", "right"], "body/arms")
    add_layer("handwear arm-l", apply_mask_rgba(clean_body, feather_mask(arm_l_full, 2)), ["arm", "left"], "body/arms")

    # 4. Skin-specific accessories (Maid Headband / Winter Crimson Scarf!)
    if skin_id == "Skin_02_Maid":
        # Extract crisp white lace maid headdress + black side ribbons from top of Skin_02_Maid!
        # Headband sits above hair crown (y=90..430) — white lace + black side bows outside chestnut hair!
        r_b, g_b, b_b = body_rgba[:, :, 0].astype(np.float32), body_rgba[:, :, 1].astype(np.float32), body_rgba[:, :, 2].astype(np.float32)
        a_b = body_rgba[:, :, 3] > 20
        # White lace frill: bright neutral (R,G,B > 185 and |R-B| < 22) above y=275, OR top crown above y=165!
        is_frill = a_b & (yy <= 285) & ((yy < 168) | ((r_b > 175) & (g_b > 175) & (b_b > 175) & (np.abs(r_b - b_b) < 28)))
        # Black side ribbons protruding left/right at y=220..445 outside head width (x < 685 or x > 979)
        is_bow = a_b & (yy >= 195) & (yy <= 450) & ((xx < 692) | (xx > 972)) & (r_b < 95) & (g_b < 95) & (b_b < 105)
        hb_m = cv2.morphologyEx((is_frill | is_bow).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        hb_m = cv2.dilate(hb_m, np.ones((3, 3), np.uint8))
        add_layer("headwear maid-band", apply_mask_rgba(body_rgba, feather_mask(hb_m > 0, 1)), ["headwear"], "head/accessories")

    if skin_id == "Skin_04_Winter":
        # Extract crimson knit scarf around neck & hanging tasseled ends!
        r_b, g_b, b_b = body_rgba[:, :, 0].astype(np.float32), body_rgba[:, :, 1].astype(np.float32), body_rgba[:, :, 2].astype(np.float32)
        a_b = body_rgba[:, :, 3] > 20
        is_scarf = a_b & (yy >= 455) & (yy <= 1080) & (xx >= 660) & (xx <= 1005) & ((r_b - g_b) > 35) & ((r_b - b_b) > 35)
        sc_m = cv2.morphologyEx(is_scarf.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        sc_m = cv2.dilate(sc_m, np.ones((3, 3), np.uint8))
        add_layer("neckwear winter-scarf", apply_mask_rgba(body_rgba, feather_mask(sc_m > 0, 1)), ["neck", "accessory"], "body/outfit")

    return layers_created


def register_reference_skin_to_master(src_path, crop_box, skin_id):
    """
    Extract crisp front figure from user's Kurisu_Live2D_Multi_Skin_8K sheet
    and register height, center X, chin/shoulder/foot anchors to Master_Front_Default (1664x2496)!
    """
    img = load_rgb(src_path)
    x0, y0, x1, y1 = crop_box
    crop = img[y0:y1, x0:x1]
    rgba = white_bg_to_rgba(crop, thresh=243)

    # Keep only the main character connected component (removes stray sheet text/lines!)
    a_bin = (rgba[:, :, 3] > 25).astype(np.uint8)
    n_cc, lbl, st, _ = cv2.connectedComponentsWithStats(a_bin)
    best = max(range(1, n_cc), key=lambda i: st[i, cv2.CC_STAT_AREA])
    # Keep components within horizontal bounds of main figure (handles slight gaps near fingers/shoes)
    bx, by, bw, bh, _ = st[best]
    keep = np.zeros_like(a_bin, dtype=bool)
    for i in range(1, n_cc):
        cx0, cy0, cw, ch, area = st[i]
        if area >= 25 and cx0 >= bx - 25 and cx0 + cw <= bx + bw + 25 and cy0 >= by - 10 and cy0 + ch <= by + bh + 25:
            keep |= (lbl == i)
    rgba[~keep] = 0

    # Compute exact tight bounding box of character
    ys, xs = np.where(rgba[:, :, 3] > 30)
    ty0, ty1 = int(ys.min()), int(ys.max())
    tx0, tx1 = int(xs.min()), int(xs.max())
    fig = rgba[ty0:ty1 + 1, tx0:tx1 + 1]

    # Master_Front_Default on 1664x2496 spans: y = 148..2434 (height = 2286), center X = 832!
    target_h = 2286
    scale = target_h / fig.shape[0]
    target_w = int(round(fig.shape[1] * scale))
    fig_up = upscale_rgba(fig, target_w, target_h)

    canvas = np.zeros((CANVAS_H, CANVAS_W, 4), dtype=np.uint8)
    # Center horizontally around x=832 using upper torso centroid (more accurate than asymmetrical coat/hair)
    torso_xs = np.where(fig_up[int(target_h * 0.25):int(target_h * 0.55), :, 3] > 40)[1]
    fig_cx = float(np.median(torso_xs)) if len(torso_xs) else target_w * 0.5
    dst_x = int(round(832 - fig_cx))
    dst_y = 148

    # Paste safely within canvas bounds
    sx0 = max(0, -dst_x)
    sy0 = max(0, -dst_y)
    dx0 = max(0, dst_x)
    dy0 = max(0, dst_y)
    pw = min(target_w - sx0, CANVAS_W - dx0)
    ph = min(target_h - sy0, CANVAS_H - dy0)
    canvas[dy0:dy0 + ph, dx0:dx0 + pw] = fig_up[sy0:sy0 + ph, sx0:sx0 + pw]

    # Save registered full preview into 02_Skins/<skin_id>/front_registered.png
    skin_art_dir = ensure_dir(f"{ROOT}/02_Skins/{skin_id}")
    save_rgba(canvas, f"{skin_art_dir}/front_registered.png")
    print(f"[Register] {skin_id}: {fig.shape[1]}x{fig.shape[0]} -> {target_w}x{target_h} aligned at ({dst_x}, {dst_y})")
    return canvas


def extract_props_and_turnarounds():
    """Extract clean standalone RGBA props & turnaround sheets into 03_RGBA_Layers/props & 01_Master_Artwork."""
    prop_dir = ensure_dir(f"{ROOT}/03_RGBA_Layers/props")
    # Extract crisp isolated props from 8K_Upscaled sheets (where they sit on pure white backgrounds!)
    # Check 01_Default_alt (7680x5120): Props box at bottom center-right: Dr Pepper, Red Flip Phone, Research Notebook
    img_alt = load_rgb(f"{REF_ORIG}/01_Default_alt.png")  # 1536x1024
    # In 01_Default_alt.png:
    # Dr Pepper: x=785..845, y=825..930
    # Red Flip Phone: x=855..908, y=820..930
    # Research Notebook: x=915..985, y=820..930
    prop_crops = [
        ("prop_dr_pepper", f"{REF_8K}/01_Default_alt.jpg", (3920, 4120, 4235, 4660), "white"),
        ("prop_phone", f"{REF_8K}/01_Default_alt.jpg", (4270, 4100, 4545, 4660), "white"),
        ("prop_notebook", f"{REF_8K}/01_Default_alt.jpg", (4570, 4100, 4930, 4660), "white"),
        ("prop_laptop", f"{REF_8K}/05_Winter.jpg", (7100, 3160, 7610, 3550), "white"),
    ]
    for pname, spath, (x0, y0, x1, y1), mode in prop_crops:
        arr = load_rgb(spath)
        H, W, _ = arr.shape
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        crop = arr[y0:y1, x0:x1]
        rgba = white_bg_to_rgba(crop, thresh=240)
        # Keep main largest component
        a_bin = (rgba[:, :, 3] > 25).astype(np.uint8)
        n_cc, lbl, st, _ = cv2.connectedComponentsWithStats(a_bin)
        if n_cc > 1:
            best = max(range(1, n_cc), key=lambda i: st[i, cv2.CC_STAT_AREA])
            rgba[lbl != best] = 0
            ys, xs = np.where(rgba[:, :, 3] > 15)
            if len(xs) > 0:
                pad = 8
                rgba = rgba[max(0, ys.min() - pad):min(rgba.shape[0], ys.max() + pad),
                            max(0, xs.min() - pad):min(rgba.shape[1], xs.max() + pad)]
        save_rgba(rgba, f"{prop_dir}/{pname}.png")
        print(f"[Prop] {pname}: {rgba.shape[1]}x{rgba.shape[0]}")

    # Also build crisp vector VAIO-style Lab Laptop (since reference crop was small/angled)
    lp = Image.new("RGBA", (420, 290), (0, 0, 0, 0))
    dl = ImageDraw.Draw(lp)
    # Screen lid
    dl.rounded_rectangle([42, 18, 378, 212], radius=12, fill=(42, 46, 56, 255), outline=(140, 146, 162, 255), width=4)
    dl.rectangle([58, 34, 362, 196], fill=(20, 28, 42, 255))
    # Subtle Steins;Gate divergence code lines on screen!
    for k, wbar in enumerate([160, 220, 130, 250, 190, 140]):
        col = (255, 168, 56, 220) if k == 0 else (112, 214, 245, 185)
        dl.rectangle([74, 52 + k * 21, 74 + wbar, 62 + k * 21], fill=col)
    # Metallic aluminum base
    dl.polygon([(14, 268), (42, 212), (378, 212), (406, 268)], fill=(198, 202, 214, 255), outline=(66, 70, 82, 255))
    dl.rounded_rectangle([14, 262, 406, 278], radius=6, fill=(138, 144, 158, 255), outline=(56, 60, 72, 255), width=2)
    dl.polygon([(66, 222), (354, 222), (368, 250), (52, 250)], fill=(64, 68, 80, 255))
    save_rgba(np.array(lp), f"{prop_dir}/prop_laptop.png")
    # 1. Divergence Meter (Nixie Tube 1.048596!)
    dm = Image.new("RGBA", (560, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(dm)
    d.rounded_rectangle([12, 95, 548, 186], radius=12, fill=(36, 32, 34, 255), outline=(92, 82, 78, 255), width=4)
    d.rounded_rectangle([24, 108, 536, 174], radius=6, fill=(48, 42, 44, 255))
    digits = ["1", ".", "0", "4", "8", "5", "9", "6"]
    for idx, ch in enumerate(digits):
        tx = 32 + idx * 62
        d.rounded_rectangle([tx, 18, tx + 52, 114], radius=22, fill=(28, 22, 24, 225), outline=(145, 130, 118, 230), width=3)
        # Warm amber nixie glow
        d.ellipse([tx + 6, 30, tx + 46, 102], fill=(255, 115, 22, 65))
        d.ellipse([tx + 12, 42, tx + 40, 92], fill=(255, 165, 45, 95))
        # Crisp glowing digit glyph via segments/strokes
        cx_t, cy_t = tx + 26, 66
        col_glow = (255, 195, 72, 255)
        if ch == ".":
            d.ellipse([cx_t - 5, cy_t + 16, cx_t + 5, cy_t + 26], fill=col_glow)
        else:
            # 7-segment crisp nixie digit
            segs = {
                "0": "abcdef", "1": "bc", "4": "bcfg", "5": "acdfg",
                "6": "acdefg", "8": "abcdefg", "9": "abcdfg"
            }[ch]
            xL, xR, yT, yM, yB = cx_t - 11, cx_t + 11, cy_t - 22, cy_t, cy_t + 22
            smap = {
                "a": [(xL, yT), (xR, yT)], "b": [(xR, yT), (xR, yM)], "c": [(xR, yM), (xR, yB)],
                "d": [(xL, yB), (xR, yB)], "e": [(xL, yM), (xL, yB)], "f": [(xL, yT), (xL, yM)],
                "g": [(xL, yM), (xR, yM)],
            }
            for s in segs:
                d.line(smap[s], fill=(255, 120, 20, 170), width=7)
                d.line(smap[s], fill=(255, 228, 135, 255), width=3)
    save_rgba(np.array(dm), f"{prop_dir}/prop_divergence_meter.png")

    # 2. Studio Headphones (anime silver/black Future Gadget Lab style)
    hp = Image.new("RGBA", (360, 320), (0, 0, 0, 0))
    d = ImageDraw.Draw(hp)
    d.arc([42, 26, 318, 285], start=180, end=360, fill=(44, 42, 48, 255), width=22)
    d.arc([50, 34, 310, 277], start=180, end=360, fill=(175, 178, 190, 255), width=8)
    for ex in [48, 312]:
        d.rounded_rectangle([ex - 26, 148, ex + 26, 258], radius=18, fill=(50, 48, 56, 255), outline=(28, 26, 32, 255), width=4)
        d.rounded_rectangle([ex - 14, 162, ex + 14, 244], radius=10, fill=(148, 52, 62, 255))
    save_rgba(np.array(hp), f"{prop_dir}/prop_headphones.png")

    # 3. Lab Erlenmeyer Flask (glowing amber/cyan Future Gadget Lab reagent)
    fl = Image.new("RGBA", (240, 280), (0, 0, 0, 0))
    d = ImageDraw.Draw(fl)
    d.polygon([(96, 32), (144, 32), (144, 108), (206, 232), (192, 256), (48, 256), (34, 232), (96, 108)],
              fill=(228, 242, 252, 165), outline=(65, 85, 108, 245))
    d.polygon([(68, 168), (172, 168), (200, 228), (188, 250), (52, 250), (40, 228)],
              fill=(196, 56, 72, 215))
    d.rounded_rectangle([88, 22, 152, 38], radius=6, fill=(220, 238, 250, 220), outline=(65, 85, 108, 245), width=3)
    save_rgba(np.array(fl), f"{prop_dir}/prop_lab_flask.png")

    # Also save turnaround views (Side / Back / 3-4) into 01_Master_Artwork/ for completeness!
    turn_src = load_rgb(f"{REF_8K}/01_Default.jpg")  # 7680x5120
    # In 01_Default.jpg top turnaround row: Side(L) ~x=3180..3660, Back ~x=4680..5260, y=130..2150
    for tname, (x0, y0, x1, y1) in [
        ("Master_Side_Default.png", (3180, 120, 3660, 2150)),
        ("Master_Back_Default.png", (4670, 120, 5280, 2150)),
        ("Master_ThreeQuarter_Default.png", (2660, 120, 3170, 2150)),
    ]:
        crop = turn_src[y0:y1, x0:x1]
        rgba = white_bg_to_rgba(crop, thresh=243)
        save_rgba(rgba, f"{ROOT}/01_Master_Artwork/{tname}")
    print("[Props & Turnarounds] Extracted 7 props + 3 turnaround views!")


def build_layout_manifest(skin_id, body_layers, ref_preview_rel):
    """Build a valid PSD2Live Layout Manifest (psd2live-layout v1) combining shared HD head, shared back hair, and per-skin body."""
    layers = []

    def layer_entry(name, rel_path, rect, tags, group, opacity=1.0, visible=True, variant=None, reference=False):
        abs_p = os.path.join(f"{ROOT}/03_RGBA_Layers", rel_path)
        im = Image.open(abs_p)
        w, h = im.size
        entry = {
            "name": name,
            "image": {"path": f"../{rel_path}", "width": w, "height": h},
            "rect": rect,
            "group": group,
            "opacity": opacity,
            "visible": visible,
        }
        if tags:
            entry["tags"] = tags
        if variant:
            entry["variant"] = variant
        if reference:
            entry["reference"] = True
        layers.append(entry)

    full_rect = {"left": 0.0, "top": 0.0, "width": float(CANVAS_W), "height": float(CANVAS_H)}
    head_rect = dict(HEAD_RECT)

    # Optional reference image (reference=true so PSD2Live shows it for comparison but does NOT export it!)
    if ref_preview_rel:
        abs_ref = os.path.join(f"{ROOT}/03_RGBA_Layers", ref_preview_rel)
        if os.path.exists(abs_ref):
            layer_entry("reference_master", ref_preview_rel, full_rect, None, "reference", opacity=0.4, visible=False, reference=True)

    # 1. Shared Multi-Segment Back Hair (back-most!)
    layer_entry("back hair base", "hair_back/back_hair_base.png", full_rect, ["hair", "back"], "hair_back")
    layer_entry("back hair-r", "hair_back/back_hair_r.png", full_rect, ["hair", "back", "right"], "hair_back")
    layer_entry("back hair-l", "hair_back/back_hair_l.png", full_rect, ["hair", "back", "left"], "hair_back")

    # 2. Per-Skin Body & Outfit layers:
    # CRITICAL Z-ORDER FIX: Place `neck` BEFORE `topwear` / `shirt` / `tie` / `winter-scarf` so the neck tucks
    # cleanly BEHIND collars & scarves with ZERO rectangular skin cut overlapping clothing!
    top_accessories = []
    neck_inserted = False
    for bl in body_layers:
        if "headwear" in bl["tags"]:
            top_accessories.append(bl)
            continue
        if (not neck_inserted) and ("top" in bl["tags"] or "neck" in bl["tags"]):
            layer_entry("neck", "head_shared/neck.png", head_rect, ["neck"], "head")
            neck_inserted = True
        layer_entry(bl["name"], f"{skin_id}/{bl['file']}", full_rect, bl["tags"], bl["group"])
    if not neck_inserted:
        layer_entry("neck", "head_shared/neck.png", head_rect, ["neck"], "head")

    # 3. Shared HD Head (1024x1024 native high density mapped onto HEAD_RECT!)
    layer_entry("ear-r", "head_shared/ear_r.png", head_rect, ["ear", "right"], "head")
    layer_entry("ear-l", "head_shared/ear_l.png", head_rect, ["ear", "left"], "head")
    layer_entry("face", "head_shared/face.png", head_rect, ["face"], "head")
    # Native Live2D face-clipped blush right on `face` (underneath eyes & front hair so blush NEVER protrudes over hair!)
    layer_entry("facedetail blush", "head_shared/facedetail_blush.png", head_rect, ["face", "detail"], "head/expressions",
                opacity=1.0, visible=True, variant={"type": "toggle", "parameter": "ParamBlush"})
    layer_entry("nose", "head_shared/nose.png", head_rect, ["nose"], "head")

    # Eyes (Right = viewer-left, Left = viewer-right)
    layer_entry("eyewhite-r", "head_shared/eyewhite_r.png", head_rect, ["eye", "white", "right"], "head/eyes")
    layer_entry("eyewhite-l", "head_shared/eyewhite_l.png", head_rect, ["eye", "white", "left"], "head/eyes")
    layer_entry("irides-r", "head_shared/irides_r.png", head_rect, ["eye", "iris", "right"], "head/eyes")
    layer_entry("irides-l", "head_shared/irides_l.png", head_rect, ["eye", "iris", "left"], "head/eyes")
    layer_entry("eyelash-r", "head_shared/eyelash_r.png", head_rect, ["eye", "lash", "right"], "head/eyes")
    layer_entry("eyelash-l", "head_shared/eyelash_l.png", head_rect, ["eye", "lash", "left"], "head/eyes")
    layer_entry("eye close-r", "head_shared/eye_close_r.png", head_rect, ["eye", "closed", "right"], "head/eyes")
    layer_entry("eye close-l", "head_shared/eye_close_l.png", head_rect, ["eye", "closed", "left"], "head/eyes")
    # Glistening tears directly on lower lash rim (under front hair, toggled by ParamTears!)
    layer_entry("facedetail tears", "head_shared/facedetail_tears.png", head_rect, ["face", "detail"], "head/expressions",
                opacity=1.0, visible=True, variant={"type": "toggle", "parameter": "ParamTears"})
    layer_entry("eyebrow-r", "head_shared/eyebrow_r.png", head_rect, ["brow", "right"], "head/eyes")
    layer_entry("eyebrow-l", "head_shared/eyebrow_l.png", head_rect, ["brow", "left"], "head/eyes")

    # Mouth & Oral Cavity
    layer_entry("mouth open", "head_shared/mouth_open.png", head_rect, ["mouth", "open"], "head/mouth")
    layer_entry("tooth-t", "head_shared/tooth_t.png", head_rect, ["teeth", "upper"], "head/mouth")
    layer_entry("tooth-b", "head_shared/tooth_b.png", head_rect, ["teeth", "lower"], "head/mouth")
    layer_entry("tongue", "head_shared/tongue.png", head_rect, ["tongue"], "head/mouth")
    layer_entry("mouth close", "head_shared/mouth_close.png", head_rect, ["mouth", "closed"], "head/mouth")

    # Front Hair (shadow + side locks + bangs) — ABOVE blush/tears so blush NEVER covers hair!
    layer_entry("front hair shadow", "head_shared/front_hair_shadow.png", head_rect, ["hair", "front"], "head/hair_front")
    layer_entry("front hair side-r", "head_shared/front_hair_side_r.png", head_rect, ["hair", "front", "right"], "head/hair_front")
    layer_entry("front hair side-l", "head_shared/front_hair_side_l.png", head_rect, ["hair", "front", "left"], "head/hair_front")
    layer_entry("front hair bangs", "head_shared/front_hair_bangs.png", head_rect, ["hair", "front"], "head/hair_front")
    # Classic anime sweat drop on right temple (toggled by ParamSweat!)
    layer_entry("facedetail sweat", "head_shared/facedetail_sweat.png", head_rect, ["face", "detail"], "head/expressions",
                opacity=1.0, visible=True, variant={"type": "toggle", "parameter": "ParamSweat"})

    # Skin-specific headwear on top of hair (e.g. Maid headband!)
    for acc in top_accessories:
        layer_entry(acc["name"], f"{skin_id}/{acc['file']}", full_rect, acc["tags"], acc["group"])

    manifest = {
        "format": "psd2live-layout",
        "version": 1,
        "name": f"Kurisu_{skin_id}",
        "canvas": {"width": CANVAS_W, "height": CANVAS_H},
        "groups": [
            {"path": "hair_back", "visible": True, "opacity": 1.0},
            {"path": "body", "visible": True, "opacity": 1.0},
            {"path": "body/legs", "visible": True, "opacity": 1.0},
            {"path": "body/outfit", "visible": True, "opacity": 1.0},
            {"path": "body/arms", "visible": True, "opacity": 1.0},
            {"path": "head", "visible": True, "opacity": 1.0},
            {"path": "head/eyes", "visible": True, "opacity": 1.0},
            {"path": "head/mouth", "visible": True, "opacity": 1.0},
            {"path": "head/expressions", "visible": True, "opacity": 1.0},
            {"path": "head/hair_front", "visible": True, "opacity": 1.0},
            {"path": "head/accessories", "visible": True, "opacity": 1.0},
        ],
        "layers": layers,
    }
    manifest_dir = ensure_dir(f"{ROOT}/03_RGBA_Layers/{skin_id}")
    manifest_path = f"{manifest_dir}/layout.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    return manifest_path


def render_composite_qa(manifest_path, skin_id):
    """Composite all visible neutral layers onto Black, White, and Checkerboard backgrounds + thumbnail for visual QA!"""
    mdir = os.path.dirname(manifest_path)
    m = json.load(open(manifest_path, encoding="utf-8"))
    comp = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    skip_in_neutral = {"facedetail blush", "facedetail gloom", "facedetail tears", "facedetail sweat",
                       "eye close-r", "eye close-l", "mouth open", "tooth-t", "tooth-b", "tongue"}
    for lyr in m["layers"]:
        if lyr.get("reference") or lyr["name"] in skip_in_neutral:
            continue
        p = os.path.normpath(os.path.join(mdir, lyr["image"]["path"]))
        im = Image.open(p).convert("RGBA")
        r = lyr["rect"]
        tw, th = int(round(r["width"])), int(round(r["height"]))
        if im.size != (tw, th):
            im = im.resize((tw, th), Image.Resampling.LANCZOS)
        comp.alpha_composite(im, (int(round(r["left"])), int(round(r["top"]))))

    # Save clean RGBA composite + 512x512 skin thumbnail!
    skin_dir = ensure_dir(f"{ROOT}/02_Skins/{skin_id}")
    comp.save(f"{skin_dir}/composite_rgba.png")

    # Bust-up square thumbnail for UI skin switcher
    thumb = comp.crop((416, 80, 1248, 912)).resize((256, 256), Image.Resampling.LANCZOS)
    bg_thumb = Image.new("RGBA", (256, 256), (28, 30, 42, 255))
    bg_thumb.alpha_composite(thumb)
    bg_thumb.convert("RGB").save(f"{skin_dir}/thumbnail.png")

    # Side-by-side QA board: Black / White / Checkerboard (scaled to 1/3 for crisp fast inspection)
    sw, sh = CANVAS_W // 3, CANVAS_H // 3
    small = comp.resize((sw, sh), Image.Resampling.LANCZOS)
    board = Image.new("RGB", (sw * 3, sh), (0, 0, 0))
    # 1. Black
    b1 = Image.new("RGBA", (sw, sh), (14, 14, 18, 255))
    b1.alpha_composite(small)
    board.paste(b1.convert("RGB"), (0, 0))
    # 2. White
    b2 = Image.new("RGBA", (sw, sh), (255, 255, 255, 255))
    b2.alpha_composite(small)
    board.paste(b2.convert("RGB"), (sw, 0))
    # 3. Checkerboard
    chk = np.zeros((sh, sw, 3), dtype=np.uint8)
    cy, cx = np.mgrid[0:sh, 0:sw]
    cpat = ((cx // 16) + (cy // 16)) % 2 == 0
    chk[cpat] = [210, 214, 222]
    chk[~cpat] = [165, 170, 180]
    b3 = Image.fromarray(chk, "RGB").convert("RGBA")
    b3.alpha_composite(small)
    board.paste(b3.convert("RGB"), (sw * 2, 0))

    qa_dir = ensure_dir(f"{ROOT}/09_QA_Report/layer_composites")
    qa_path = f"{qa_dir}/{skin_id}_qa_board.png"
    board.save(qa_path)
    return qa_path


def main():
    print("=== Project CHRISTINA Semantic RGBA Layer Decomposition ===")
    decompose_shared_hd_head()
    decompose_shared_back_hair()
    extract_props_and_turnarounds()

    # Load under-jacket occlusion-completed plate for Skin_00_Default
    uj_1x = chroma_green_to_rgba(load_rgb(f"{ROOT}/03_RGBA_Layers/plates/Plate_Body_UnderJacket_Default.png"))
    uj_2x = upscale_rgba(uj_1x, CANVAS_W, CANVAS_H)

    # 1. Skins 00..03 (Nano Banana 3 pixel-locked chroma-green plates!)
    nb_skins = [
        ("Skin_00_Default", f"{ROOT}/02_Skins/Skin_00_Default/front_raw.png"),
        ("Skin_01_LabCoat", f"{ROOT}/02_Skins/Skin_01_LabCoat/front_raw.png"),
        ("Skin_02_Maid", f"{ROOT}/02_Skins/Skin_02_Maid/front_raw.png"),
        ("Skin_03_Swimsuit", f"{ROOT}/02_Skins/Skin_03_Swimsuit/front_raw.png"),
    ]
    manifests = {}
    for sid, raw_p in nb_skins:
        rgba_1x = chroma_green_to_rgba(load_rgb(raw_p))
        rgba_2x = upscale_rgba(rgba_1x, CANVAS_W, CANVAS_H)
        save_rgba(rgba_2x, f"{ROOT}/02_Skins/{sid}/front_registered.png")
        bl = split_standard_body_parts(
            rgba_2x,
            f"{ROOT}/03_RGBA_Layers/{sid}",
            sid,
            under_jacket_rgba=uj_2x if sid == "Skin_00_Default" else None,
        )
        mpath = build_layout_manifest(sid, bl, None)
        qa_p = render_composite_qa(mpath, sid)
        manifests[sid] = mpath
        print(f"[DONE] {sid}: {len(bl)} body layers -> {qa_p}")

    # 2. Skins 04..07 (Registered & Head-Unified from user's Kurisu_Live2D_Multi_Skin_8K packs!)
    # Coordinates in 8K_Upscaled (5x of Original_PNG for 1536x1024 -> 7680x5120, 7.5x for 768x1024 -> 5760x7680)
    ref_skins = [
        ("Skin_04_Winter", f"{REF_8K}/05_Winter.jpg", (1050, 50, 1850, 2400)),
        ("Skin_05_SERN", f"{REF_8K}/06_SERN_SciFi.jpg", (850, 50, 1780, 2450)),
        ("Skin_06_Pajamas", f"{REF_8K}/07_Pajamas_alt.jpg", (0, 0, 2460, 7680)),
        ("Skin_07_EveningDress", f"{REF_8K}/08_Evening_Gown_alt.jpg", (0, 0, 2460, 7680)),
    ]
    for sid, spath, cbox in ref_skins:
        reg_2x = register_reference_skin_to_master(spath, cbox, sid)
        bl = split_standard_body_parts(reg_2x, f"{ROOT}/03_RGBA_Layers/{sid}", sid)
        mpath = build_layout_manifest(sid, bl, None)
        qa_p = render_composite_qa(mpath, sid)
        manifests[sid] = mpath
        print(f"[DONE] {sid}: {len(bl)} body layers -> {qa_p}")

    with open(f"{ROOT}/03_RGBA_Layers/all_manifests.json", "w", encoding="utf-8") as f:
        json.dump(manifests, f, indent=2)
    print("=== ALL 8 SKINS DECOMPOSED & QA COMPOSITES GENERATED ===")


if __name__ == "__main__":
    main()
