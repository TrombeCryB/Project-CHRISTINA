#!/usr/bin/env python3
"""
Build official Steins;Gate Re:Boot native RGBA Live2D layers & layout.json manifests
for Skin_08_Reboot_Default (牧瀬紅莉栖ab) and Skin_09_Reboot_LabCoat (牧瀬紅莉栖ab_白衣).

Preserves 100% native 1:1 E-mote pixel resolution inside 1024x1024 shared HD head layers
and registers the full body cleanly onto Project CHRISTINA's canonical 1664x2496 canvas
for zero-drift hot-swapping across all 10 skins.
"""
import argparse
import os
import sys
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = Path(__file__).resolve().parent.parent
EMOTE_BASE = Path(os.environ.get("EMOTE_DIR", str(REPO_ROOT / "08_Automation" / "emote_decomp")))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import emote_renderer as er

# Canonical Project CHRISTINA canvas (1664 x 2496)
CANVAS_W = 1664
CANVAS_H = 2496

# E-mote world bounding box of Kurisu (top of hair y=-400 to soles of boots y=4408, horizontal center x=55)
WORLD_Y_TOP = -400.0
WORLD_Y_BOT = 4408.0
WORLD_CX = 55.0

TARGET_Y_TOP = 145.0
TARGET_Y_BOT = 2437.0
TARGET_CX = 832.0
BODY_SCALE = (TARGET_Y_BOT - TARGET_Y_TOP) / (WORLD_Y_BOT - WORLD_Y_TOP)  # ~0.476705

# 1024x1024 native 1:1 HD head window in E-mote world coordinates
# Covers all face, ears, front hair, side hair, neck cleanly at 1:1 original pixel sharpness!
HEAD_SIZE = 1024
HEAD_WX0 = -472.0
HEAD_WY0 = -430.0
HEAD_RECT = {
    "left": round(TARGET_CX + (HEAD_WX0 - WORLD_CX) * BODY_SCALE, 2),
    "top": round(TARGET_Y_TOP + (HEAD_WY0 - WORLD_Y_TOP) * BODY_SCALE, 2),
    "width": round(HEAD_SIZE * BODY_SCALE, 2),
    "height": round(HEAD_SIZE * BODY_SCALE, 2),
}


def ensure_dir(p: Path) -> Path:
    p.mkdir(parents=True, exist_ok=True)
    return p


def render_items_on_world(ev, items, wx0, wy0, out_w, out_h, scale=1.0):
    """Render a subset of E-mote draw items onto a target RGBA canvas covering world [wx0..wx0+out_w/scale, wy0..]."""
    canvas = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    ordered = sorted(items, key=lambda it: (it["z"], it["order"]))
    for item in ordered:
        w = int(round(item["meta"]["width"]))
        h = int(round(item["meta"]["height"]))
        lf = int(round(item["meta"]["left"]))
        tp = int(round(item["meta"]["top"]))
        ox = float(item["meta"].get("originX", w / 2.0))
        oy = float(item["meta"].get("originY", h / 2.0))

        tex = ev.get_tex(item["src"])
        crop = tex.crop((lf, tp, lf + w, tp + h))
        if item["opa"] < 0.999:
            arr = np.array(crop, dtype=np.float32)
            arr[:, :, 3] *= item["opa"]
            crop = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

        # Multiply blend mode (bm=19) or normal alpha composite
        M_world = item["mat"]
        # Transform world -> output pixel: px = (wx - wx0) * scale, py = (wy - wy0) * scale
        S_out = np.array([
            [scale, 0.0, -wx0 * scale],
            [0.0, scale, -wy0 * scale],
            [0.0, 0.0, 1.0],
        ], dtype=np.float64)
        M = S_out @ M_world

        corners_loc = np.array([
            [-ox, -oy, 1.0],
            [w - ox, -oy, 1.0],
            [w - ox, h - oy, 1.0],
            [-ox, h - oy, 1.0],
        ]).T
        corners_p = M @ corners_loc
        xs = corners_p[0]
        ys = corners_p[1]
        x0 = max(0, int(math.floor(xs.min())) - 1)
        y0 = max(0, int(math.floor(ys.min())) - 1)
        x1 = min(out_w, int(math.ceil(xs.max())) + 1)
        y1 = min(out_h, int(math.ceil(ys.max())) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        bw, bh = x1 - x0, y1 - y0

        # Fast exact copy when scale=1 and identity rotation
        sx = math.hypot(M[0, 0], M[1, 0])
        sy = math.hypot(M[0, 1], M[1, 1])
        rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
        if abs(rot) < 0.05 and abs(sx - 1.0) < 1e-4 and abs(sy - 1.0) < 1e-4:
            px = int(round(M[0, 2] - ox))
            py = int(round(M[1, 2] - oy))
            if item.get("bm") == 19:
                # Multiply onto canvas where canvas already has content
                sub = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
                sub.alpha_composite(crop, (px, py))
                canvas = multiply_composite(canvas, sub)
            else:
                canvas.alpha_composite(crop, (px, py))
        else:
            T_dst = np.array([[1, 0, x0], [0, 1, y0], [0, 0, 1]], dtype=np.float64)
            T_src = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1]], dtype=np.float64)
            try:
                inv = T_src @ np.linalg.inv(M) @ T_dst
            except np.linalg.LinAlgError:
                continue
            coeffs = (inv[0, 0], inv[0, 1], inv[0, 2], inv[1, 0], inv[1, 1], inv[1, 2])
            warped = crop.transform((bw, bh), Image.AFFINE, coeffs, resample=Image.BICUBIC)
            if item.get("bm") == 19:
                sub = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
                sub.alpha_composite(warped, (x0, y0))
                canvas = multiply_composite(canvas, sub)
            else:
                canvas.alpha_composite(warped, (x0, y0))
    return canvas


def multiply_composite(base_img: Image.Image, top_img: Image.Image) -> Image.Image:
    b = np.array(base_img, dtype=np.float32) / 255.0
    t = np.array(top_img, dtype=np.float32) / 255.0
    ta = t[:, :, 3:4]
    ba = b[:, :, 3:4]
    # Multiply RGB where base exists
    mul_rgb = b[:, :, :3] * t[:, :, :3]
    out_rgb = b[:, :, :3] * (1.0 - ta) + mul_rgb * ta
    out_a = ba
    out = np.concatenate([out_rgb, out_a], axis=2)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), "RGBA")


def render_body_canvas(ev, items):
    """Render items directly into canonical 1664x2496 canvas."""
    wx0 = WORLD_CX - TARGET_CX / BODY_SCALE
    wy0 = WORLD_Y_TOP - TARGET_Y_TOP / BODY_SCALE
    return render_items_on_world(ev, items, wx0, wy0, CANVAS_W, CANVAS_H, scale=BODY_SCALE)


def render_head_canvas(ev, items):
    """Render items at 1:1 native pixel resolution into 1024x1024 HD head canvas."""
    return render_items_on_world(ev, items, HEAD_WX0, HEAD_WY0, HEAD_SIZE, HEAD_SIZE, scale=1.0)


def render_icon_at_ref(ev, ref_item, icon_id, src_name=None):
    """Render an alternate icon (e.g. closed eye 0045/0050 or open mouth 0016) at ref_item's exact transform."""
    src = src_name or ref_item["src"]
    meta = ev.sources[src]["icon"][icon_id]
    alt = dict(ref_item, src=src, icon=icon_id, meta=meta, opa=1.0, bm=0)
    return render_head_canvas(ev, [alt])


def has_any(path, keys):
    return any(k in path for k in keys)


def clip_to_mask(img: Image.Image, mask_img: Image.Image, erode_px=0) -> Image.Image:
    arr = np.array(img, dtype=np.float32)
    m = np.array(mask_img, dtype=np.float32)[:, :, 3] / 255.0
    if erode_px > 0:
        m_img = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(erode_px * 2 + 1))
        m = np.array(m_img, dtype=np.float32) / 255.0
    arr[:, :, 3] *= m
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def split_leg_into_3(leg_img: Image.Image):
    """Split a full leg+boot 1664x2496 RGBA image cleanly into thigh, calf/leg, and emerald boot with smooth joint overlaps."""
    arr = np.array(leg_img)
    alpha = arr[:, :, 3]
    ys, xs = np.where(alpha > 20)
    if len(ys) == 0:
        empty = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        return empty, empty, empty
    y_top, y_bot = int(ys.min()), int(ys.max())
    # Detect green emerald boot boundary: boots have green > red*1.05 or distinct wider cuff near bottom!
    # In canonical 1664x2496: leg spans y≈1115..2437
    # Knee is around y=1720, boot cuff starts around y=2075
    r = arr[:, :, 0].astype(np.float32)
    g = arr[:, :, 1].astype(np.float32)
    b = arr[:, :, 2].astype(np.float32)
    # Find topmost row with green boot pixels (g > r + 4 and y > 1950)
    boot_rows = np.where(((g > r + 4) & (alpha > 80)).any(axis=1))[0]
    boot_rows = boot_rows[boot_rows > 1920]
    y_boot_top = int(boot_rows.min()) if len(boot_rows) > 0 else 2075
    y_knee = int(y_top + (y_boot_top - y_top) * 0.56)
    print(f"    leg split: y_top={y_top}, y_knee={y_knee}, y_boot_top={y_boot_top}, y_bot={y_bot}")

    H, W = alpha.shape
    yy = np.arange(H)[:, None]

    # Thigh: y <= y_knee + 18 (soft fade over 16px at bottom so knee bends smoothly)
    w_thigh = np.clip((y_knee + 22 - yy) / 18.0, 0.0, 1.0)
    # Calf/Leg: y >= y_knee - 14 AND y <= y_boot_top + 48 (tucks inside boot cuff!)
    w_leg_top = np.clip((yy - (y_knee - 18)) / 18.0, 0.0, 1.0)
    w_leg_bot = np.clip((y_boot_top + 60 - yy) / 20.0, 0.0, 1.0)
    w_leg = w_leg_top * w_leg_bot
    # Boot: y >= y_boot_top - 4 (crisp cuff edge; remove dark leg stalk sticking above cuff only by alpha)
    # Actually the boot cuff wraps around the ankle; keep everything below y_boot_top + 10 and green/bright pixels at y_boot_top..y_boot_top+60
    # Better yet: smooth fade at y_boot_top + 15 for the leg behind boot, and boot starts cleanly at y_boot_top - 2!
    # Wait: above y_boot_top+35 the dark tights peek through the V-slit of the boot cuff!
    # Separate tights from boot in the transition band [y_boot_top - 2, y_boot_top + 95]:
    # Tights are dark brown (r > g, low saturation green); boot is teal/green (g >= r - 2) or dark zipper/outline adjacent to green!
    band = (yy >= y_boot_top - 2) & (yy <= y_boot_top + 95)
    is_green_boot = (g >= r - 3) & (alpha > 30)
    # Dilate green boot mask horizontally/vertically slightly to capture dark boot outlines/zipper
    boot_seed = Image.fromarray((is_green_boot.astype(np.uint8) * 255)).filter(ImageFilter.MaxFilter(9))
    boot_seed_mask = (np.array(boot_seed) > 128) | (yy > y_boot_top + 95)
    w_boot = np.where((yy >= y_boot_top - 2) & boot_seed_mask, 1.0, 0.0).astype(np.float32)
    # Smooth boot mask edge slightly (1px)
    w_boot_img = Image.fromarray((w_boot * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    w_boot = np.array(w_boot_img, dtype=np.float32) / 255.0

    def masked(weight):
        out = arr.copy().astype(np.float32)
        out[:, :, 3] *= weight
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")

    return masked(w_thigh), masked(w_leg), masked(w_boot)


def build_mouth_components(ev, mouth_ref):
    """Build mouth_close, mouth_open, tongue, tooth_t, tooth_b directly from official Re:Boot 0000 & 0016 sprites."""
    mouth_close = render_icon_at_ref(ev, mouth_ref, "0000")
    raw_open = render_icon_at_ref(ev, mouth_ref, "0016")

    # Inspect raw_open pixels to cleanly separate burgundy oral cavity, pink tongue, and subtle ivory teeth
    arr = np.array(raw_open)
    a = arr[:, :, 3]
    ys, xs = np.where(a > 20)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0

    r = arr[:, :, 0].astype(np.float32)
    g = arr[:, :, 1].astype(np.float32)
    b = arr[:, :, 2].astype(np.float32)

    # Inside the open mouth (0016):
    # - Lip outline & upper shadow: dark brown/burgundy (r < 140)
    # - Pink tongue interior: warmer brighter rose (r > 155, r - g > 30, a > 200) inside upper/mid mouth
    # - Lower lip highlight sits BELOW the bottom outline (lower alpha or pale skin-pink)
    yy, xx = np.mgrid[0:HEAD_SIZE, 0:HEAD_SIZE]
    is_interior = (a > 220) & (r < 215) & (yy > y0 + 4) & (yy < y1 - 8)
    is_tongue_px = is_interior & (r > 145) & ((r - g) > 28) & (yy > cy - 4)

    # Create mouth_open: keep official lip border + lower-lip highlight + dark burgundy cavity interior
    open_arr = arr.copy()
    # Darken the tongue pixels slightly inside mouth_open so mouth_open serves as clean deep oral cavity backdrop
    cavity_col = np.array([96, 46, 58], dtype=np.float32)
    t_mask = is_tongue_px.astype(np.float32)
    t_blur = np.array(Image.fromarray((t_mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32) / 255.0
    for ch in range(3):
        open_arr[:, :, ch] = np.clip(open_arr[:, :, ch] * (1.0 - t_blur * 0.65) + cavity_col[ch] * (t_blur * 0.65), 0, 255).astype(np.uint8)
    mouth_open = Image.fromarray(open_arr, "RGBA")

    # Tongue layer: official warm-rose pixels extracted from 0016
    tongue_arr = arr.copy()
    tongue_arr[:, :, 3] = np.clip(t_blur * 255.0, 0, 255).astype(np.uint8)
    tongue = Image.fromarray(tongue_arr, "RGBA")

    # Subtle upper teeth (inspired by Re:Boot 0012 ivory upper teeth bar, tucked right under upper lip!)
    tooth_t = Image.new("RGBA", (HEAD_SIZE, HEAD_SIZE), (0, 0, 0, 0))
    dt = ImageDraw.Draw(tooth_t)
    tw = (x1 - x0) * 0.42
    dt.rounded_rectangle([cx - tw / 2, y0 + 5, cx + tw / 2, y0 + 13], radius=3, fill=(246, 240, 234, 235))
    # Clip teeth strictly inside dark interior of 0016
    inner_mask = np.where((a > 220) & (yy > y0 + 4) & (yy < y1 - 10), 255, 0).astype(np.uint8)
    inner_mask_img = Image.fromarray(inner_mask).filter(ImageFilter.MinFilter(3))
    im_arr = np.array(inner_mask_img, dtype=np.float32) / 255.0
    tt_arr = np.array(tooth_t, dtype=np.float32)
    tt_arr[:, :, 3] *= im_arr
    tooth_t = Image.fromarray(np.clip(tt_arr, 0, 255).astype(np.uint8), "RGBA")

    # Subtle lower teeth hint
    tooth_b = Image.new("RGBA", (HEAD_SIZE, HEAD_SIZE), (0, 0, 0, 0))
    db = ImageDraw.Draw(tooth_b)
    db.rounded_rectangle([cx - tw * 0.36, y1 - 18, cx + tw * 0.36, y1 - 13], radius=2, fill=(242, 235, 228, 170))
    tb_arr = np.array(tooth_b, dtype=np.float32)
    tb_arr[:, :, 3] *= im_arr
    tooth_b = Image.fromarray(np.clip(tb_arr, 0, 255).astype(np.uint8), "RGBA")

    return mouth_close, mouth_open, tongue, tooth_t, tooth_b


def build_expression_overlays(face_img, ew_r_img, ew_l_img, blush_raw):
    """Build native E-mote blush (raw unchopped 0018 for GPU Multiply + face mask), gloom, tears, and sweat."""
    # 1. Official Re:Boot cheek blush (0018): keep RAW soft edges (ZERO hard binary chopping!).
    # Rigged in PSD2Live with GPU masked_by=[face] + blend_mode='Multiply' just like E-mote face_cheekmask + bm=19!
    b_arr = np.array(blush_raw, dtype=np.float32)
    b_arr[:, :, 0] = np.clip(b_arr[:, :, 0] * 1.03, 0, 255)
    b_arr[:, :, 1] = np.clip(b_arr[:, :, 1] * 0.90, 0, 255)
    b_arr[:, :, 2] = np.clip(b_arr[:, :, 2] * 0.92, 0, 255)
    b_arr[:, :, 3] = np.clip(b_arr[:, :, 3] * 1.38, 0, 255)
    blush = Image.fromarray(b_arr.astype(np.uint8), "RGBA")

    # 2. Gloom: soft forehead shadow gradient (GPU masked_by=[face] + Multiply in PSD2Live!)
    f_arr = np.array(face_img)
    ys, xs = np.where(f_arr[:, :, 3] > 200)
    fy0, fy1 = int(ys.min()), int(ys.max())
    gloom_arr = np.zeros((HEAD_SIZE, HEAD_SIZE, 4), dtype=np.float32)
    yy = np.arange(HEAD_SIZE)[:, None]
    grad = np.clip(1.0 - (yy - fy0) / ((fy1 - fy0) * 0.58), 0.0, 1.0) ** 1.4
    gloom_arr[:, :, 0] = 68
    gloom_arr[:, :, 1] = 64
    gloom_arr[:, :, 2] = 92
    gloom_arr[:, :, 3] = grad * 160.0
    gloom = Image.fromarray(gloom_arr.astype(np.uint8), "RGBA")

    # 3. Tears: glistening anime teardrops anchored right beneath the visible lower-outer sclera of both eyes
    tears = Image.new("RGBA", (HEAD_SIZE, HEAD_SIZE), (0, 0, 0, 0))
    td = ImageDraw.Draw(tears)
    for ew_img, side in [(ew_r_img, "r"), (ew_l_img, "l")]:
        ea = np.array(ew_img)[:, :, 3]
        eys, exs = np.where(ea > 120)
        if len(eys) == 0:
            continue
        ex0, ex1, ey0, ey1 = int(exs.min()), int(exs.max()), int(eys.min()), int(eys.max())
        # Place clearly inside visible cheek (not hidden under side hair!)
        tx = ex0 + int((ex1 - ex0) * 0.36) if side == "r" else ex0 + int((ex1 - ex0) * 0.62)
        ty = ey1 + 2
        # Lower-lid tear well
        td.ellipse([tx - 15, ty - 7, tx + 15, ty + 8], fill=(176, 224, 255, 215), outline=(108, 162, 212, 185), width=1)
        td.ellipse([tx - 7, ty - 4, tx + 4, ty + 2], fill=(255, 255, 255, 245))
        # Falling teardrop on visible cheek
        dy = ty + 24
        if side == "r":
            td.polygon([(tx, dy - 14), (tx - 9, dy + 6), (tx + 9, dy + 6)], fill=(170, 222, 255, 225))
            td.ellipse([tx - 9, dy - 2, tx + 9, dy + 15], fill=(170, 222, 255, 232), outline=(102, 158, 210, 185), width=1)
            td.ellipse([tx - 5, dy + 2, tx, dy + 8], fill=(255, 255, 255, 248))
        else:
            dy2 = ty + 18
            td.polygon([(tx, dy2 - 10), (tx - 7, dy2 + 5), (tx + 7, dy2 + 5)], fill=(174, 224, 255, 215))
            td.ellipse([tx - 7, dy2 - 2, tx + 7, dy2 + 11], fill=(174, 224, 255, 222), outline=(108, 162, 212, 175), width=1)
            td.ellipse([tx - 4, dy2 + 1, tx, dy2 + 6], fill=(255, 255, 255, 242))
    tears = tears.filter(ImageFilter.GaussianBlur(0.5))

    # 4. Sweat: crisp anime sweatdrop cleanly placed on viewer-right temple edge
    sweat = Image.new("RGBA", (HEAD_SIZE, HEAD_SIZE), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sweat)
    fx1 = int(xs.max())
    sx = fx1 - 12
    sy = fy0 + int((fy1 - fy0) * 0.28)
    sd.polygon([(sx, sy - 24), (sx - 11, sy + 6), (sx + 11, sy + 6)], fill=(175, 224, 255, 230))
    sd.ellipse([sx - 11, sy - 5, sx + 11, sy + 18], fill=(175, 224, 255, 235), outline=(88, 128, 170, 220), width=2)
    sd.ellipse([sx - 5, sy + 2, sx + 1, sy + 10], fill=(255, 255, 255, 245))

    return blush, gloom, tears, sweat


def build_shared_head_and_backhair(ev_ab):
    """Extract 100% official Re:Boot 1024x1024 HD head & 1664x2496 back hair shared by both Re:Boot skins."""
    draws, _ = ev_ab.collect_draws({"arm_type": 0, "face_cheek": 0})
    draws_blush, _ = ev_ab.collect_draws({"arm_type": 0, "face_cheek": 1})

    head_dir = ensure_dir(REPO_ROOT / "03_RGBA_Layers" / "head_reboot")
    bh_dir = ensure_dir(REPO_ROOT / "03_RGBA_Layers" / "hair_back_reboot")

    # Classify head & back-hair items cleanly
    back_hair_items = [it for it in draws if "後髪_le" in it["path"]]
    neck_items = [it for it in draws if "首_le" in it["path"] and it["icon"] in ("0026", "0202")]
    ear_r_items = [it for it in draws if "追加パーツプレーン_le131" in it["path"]]  # viewer-left ear
    ear_l_items = [it for it in draws if "耳R_le" in it["path"]]  # viewer-right ear
    face_items = [it for it in draws if "face_parts.輪郭" in it["path"]]  # 0023 + 0105 contour line
    nose_items = [it for it in draws if "鼻_le" in it["path"]]  # 0024 + 0203
    blush_items = [it for it in draws_blush if "face_parts.頬_2" in it["path"]]

    # Eyes: E-mote 目L -> Live2D right (-r, viewer-left); E-mote 目R -> Live2D left (-l, viewer-right)
    eyewhite_r_items = [it for it in draws if "白目L_le/shirome" in it["path"]]
    eyewhite_l_items = [it for it in draws if "白目R_le/shirome" in it["path"]]
    irides_r_items = [it for it in draws if "face_parts.瞳L" in it["path"] and "le73" not in it["path"] and "le79" not in it["path"]]
    irides_l_items = [it for it in draws if "face_parts.瞳R" in it["path"] and "le73" not in it["path"] and "le79" not in it["path"]]

    # Open eyelashes + eyelid creases (exclude see-through-bangs copies le149..152 & 目影)
    eyelash_r_items = [
        it for it in draws
        if ("face_parts.目L" in it["path"] and it["path"].endswith("/mabuta"))
        or ("追加パーツプレーン_le155" in it["path"] and "le151" not in it["path"])
        or ("追加パーツプレーン_le153" in it["path"] and "le149" not in it["path"])
    ]
    eyelash_l_items = [
        it for it in draws
        if ("face_parts.目R" in it["path"] and it["path"].endswith("/mabuta"))
        or ("追加パーツプレーン_le156" in it["path"] and "le152" not in it["path"])
        or ("追加パーツプレーン_le154" in it["path"] and "le150" not in it["path"])
    ]
    mabuta_r_ref = [it for it in draws if "face_parts.目L" in it["path"] and it["path"].endswith("/mabuta")][0]
    mabuta_l_ref = [it for it in draws if "face_parts.目R" in it["path"] and it["path"].endswith("/mabuta")][0]

    # Eyebrows (exclude 眉影 see-through copies)
    eyebrow_r_items = [it for it in draws if "face_parts.眉L" in it["path"] and "眉影" not in it["path"]]
    eyebrow_l_items = [it for it in draws if "face_parts.眉R" in it["path"] and "眉影" not in it["path"]]

    # Mouth reference
    mouth_ref = [it for it in draws if "face_parts.口_基礎" in it["path"]][0]

    # Front hair shadows (cast shadows on face: le11, le12, le10, le9, le178, le177, le176)
    fh_shadow_items = [
        it for it in draws
        if has_any(it["path"], [
            "追加パーツシンクロモデル_le11", "追加パーツシンクロモデル_le12",
            "追加パーツプレーン_le10/", "追加パーツプレーン_le9/",
            "追加パーツプレーン_le178/", "追加パーツプレーン_le177/", "追加パーツプレーン_le176/",
        ])
    ]

    # Front side hair: E-mote 横髪L -> side_r (viewer-left); 横髪R -> side_l (viewer-right)
    fh_side_r_items = [it for it in draws if "横髪L_le" in it["path"]]
    fh_side_l_items = [it for it in draws if "横髪R_le" in it["path"]]

    # Front bangs (all 前髪_le except shadow items)
    shadow_set = set(id(x) for x in fh_shadow_items)
    fh_bangs_items = [it for it in draws if "前髪_le" in it["path"] and id(it) not in shadow_set]

    print(
        f"Head counts: neck={len(neck_items)} earR={len(ear_r_items)} earL={len(ear_l_items)} "
        f"face={len(face_items)} nose={len(nose_items)} eyeWR={len(eyewhite_r_items)} eyeWL={len(eyewhite_l_items)} "
        f"irisR={len(irides_r_items)} irisL={len(irides_l_items)} lashR={len(eyelash_r_items)} lashL={len(eyelash_l_items)} "
        f"browR={len(eyebrow_r_items)} browL={len(eyebrow_l_items)} fhShad={len(fh_shadow_items)} "
        f"fhSideR={len(fh_side_r_items)} fhSideL={len(fh_side_l_items)} fhBangs={len(fh_bangs_items)} backHair={len(back_hair_items)}"
    )

    # Render all 1024x1024 HD head layers
    neck_img = render_head_canvas(ev_ab, neck_items)
    ear_r_img = render_head_canvas(ev_ab, ear_r_items)
    ear_l_img = render_head_canvas(ev_ab, ear_l_items)
    face_img = render_head_canvas(ev_ab, face_items)
    nose_img = render_head_canvas(ev_ab, nose_items)
    eyewhite_r_img = render_head_canvas(ev_ab, eyewhite_r_items)
    eyewhite_l_img = render_head_canvas(ev_ab, eyewhite_l_items)
    irides_r_img = render_head_canvas(ev_ab, irides_r_items)
    irides_l_img = render_head_canvas(ev_ab, irides_l_items)
    eyelash_r_img = render_head_canvas(ev_ab, eyelash_r_items)
    eyelash_l_img = render_head_canvas(ev_ab, eyelash_l_items)
    eye_close_r_img = render_icon_at_ref(ev_ab, mabuta_r_ref, "0045")
    eye_close_l_img = render_icon_at_ref(ev_ab, mabuta_l_ref, "0050")
    eyebrow_r_img = render_head_canvas(ev_ab, eyebrow_r_items)
    eyebrow_l_img = render_head_canvas(ev_ab, eyebrow_l_items)
    mouth_close_img, mouth_open_img, tongue_img, tooth_t_img, tooth_b_img = build_mouth_components(ev_ab, mouth_ref)

    blush_items_normal = [dict(it, bm=0) for it in blush_items]
    blush_raw = render_head_canvas(ev_ab, blush_items_normal)
    blush_img, gloom_img, tears_img, sweat_img = build_expression_overlays(
        face_img, eyewhite_r_img, eyewhite_l_img, blush_raw
    )

    # Keep raw unchopped front hair shadow — GPU masked_by=[face] + soft opacity in PSD2Live!
    fh_shadow_img = render_head_canvas(ev_ab, [dict(it, bm=0) for it in fh_shadow_items])
    sh_arr = np.array(fh_shadow_img, dtype=np.float32)
    sh_arr[:, :, 3] = np.clip(sh_arr[:, :, 3] * 0.62, 0, 255)
    fh_shadow_img = Image.fromarray(sh_arr.astype(np.uint8), "RGBA")
    fh_side_r_img = render_head_canvas(ev_ab, fh_side_r_items)
    fh_side_l_img = render_head_canvas(ev_ab, fh_side_l_items)
    fh_bangs_img = render_head_canvas(ev_ab, fh_bangs_items)

    head_files = {
        "neck.png": neck_img,
        "ear_r.png": ear_r_img,
        "ear_l.png": ear_l_img,
        "face.png": face_img,
        "facedetail_blush.png": blush_img,
        "facedetail_gloom.png": gloom_img,
        "nose.png": nose_img,
        "eyewhite_r.png": eyewhite_r_img,
        "eyewhite_l.png": eyewhite_l_img,
        "irides_r.png": irides_r_img,
        "irides_l.png": irides_l_img,
        "eyelash_r.png": eyelash_r_img,
        "eyelash_l.png": eyelash_l_img,
        "eye_close_r.png": eye_close_r_img,
        "eye_close_l.png": eye_close_l_img,
        "facedetail_tears.png": tears_img,
        "eyebrow_r.png": eyebrow_r_img,
        "eyebrow_l.png": eyebrow_l_img,
        "mouth_open.png": mouth_open_img,
        "tooth_t.png": tooth_t_img,
        "tooth_b.png": tooth_b_img,
        "tongue.png": tongue_img,
        "mouth_close.png": mouth_close_img,
        "front_hair_shadow.png": fh_shadow_img,
        "front_hair_side_r.png": fh_side_r_img,
        "front_hair_side_l.png": fh_side_l_img,
        "front_hair_bangs.png": fh_bangs_img,
        "facedetail_sweat.png": sweat_img,
    }
    for fn, im in head_files.items():
        im.save(head_dir / fn)

    # Split back_hair into base (crown+center), right (viewer-left), left (viewer-right) for multi-chain hair physics!
    bh_base_items, bh_r_items, bh_l_items = [], [], []
    for it in back_hair_items:
        w = it["meta"]["width"]
        ox = it["meta"].get("originX", w / 2.0)
        cx_world = it["mat"][0, 2] - ox + w / 2.0
        if it["icon"] == "0019":  # crown top
            bh_base_items.append(it)
        elif cx_world < -20:  # viewer-left back locks -> back_hair_r
            bh_r_items.append(it)
        elif cx_world > 160:  # viewer-right back locks -> back_hair_l
            bh_l_items.append(it)
        else:
            bh_base_items.append(it)

    print(f"Back hair split: base={len(bh_base_items)}, r={len(bh_r_items)}, l={len(bh_l_items)}")
    render_body_canvas(ev_ab, bh_base_items).save(bh_dir / "back_hair_base.png")
    render_body_canvas(ev_ab, bh_r_items).save(bh_dir / "back_hair_r.png")
    render_body_canvas(ev_ab, bh_l_items).save(bh_dir / "back_hair_l.png")

    # Save head_reboot QA preview (default + blush + closed eyes + open mouth)
    qa_dir = ensure_dir(EMOTE_BASE / "qa_reboot_layers")
    for mode in ("neutral", "blush_open", "closed_tears"):
        comp = Image.new("RGBA", (HEAD_SIZE, HEAD_SIZE), (36, 40, 48, 255))
        order = ["neck.png", "ear_r.png", "ear_l.png", "face.png"]
        if mode == "blush_open":
            order += ["facedetail_blush.png"]
        order += ["nose.png"]
        if mode == "closed_tears":
            order += ["eye_close_r.png", "eye_close_l.png", "facedetail_tears.png"]
        else:
            # Clip irises to eyewhites like Live2D does!
            order += ["eyewhite_r.png", "eyewhite_l.png", "_CLIP_IRISES_", "eyelash_r.png", "eyelash_l.png"]
        order += ["eyebrow_r.png", "eyebrow_l.png"]
        if mode == "blush_open":
            order += ["mouth_open.png", "tooth_t.png", "tooth_b.png", "tongue.png"]
        else:
            order += ["mouth_close.png"]
        order += ["front_hair_shadow.png", "front_hair_side_r.png", "front_hair_side_l.png", "front_hair_bangs.png"]
        if mode == "closed_tears":
            order += ["facedetail_sweat.png"]
        for step in order:
            if step == "_CLIP_IRISES_":
                comp.alpha_composite(clip_to_mask(irides_r_img, eyewhite_r_img))
                comp.alpha_composite(clip_to_mask(irides_l_img, eyewhite_l_img))
            else:
                comp.alpha_composite(head_files[step])
        comp.convert("RGB").save(qa_dir / f"head_qa_{mode}.png")
    print(f"Saved head QA previews to {qa_dir}")


def filter_body_draws(draws):
    return [
        it for it in sorted(draws, key=lambda x: (x["z"], x["order"]))
        if "head_parts." not in it["path"]
        and "eff_" not in it["path"]
        and "add_mask" not in it["path"]
        and it["stencilType"] == 0
        and not (it["src"] in ("tex#002", "tex#003") and it["meta"]["width"] > 1200 and it["meta"]["height"] > 1600)
        and not ("首_le" in it["path"] and it["icon"] in ("0026", "0202"))
    ]


def build_body_skin(ev, skin_id: str, is_labcoat: bool):
    """Build E-mote-faithful dual-pose (Pose A hanging arms + Pose B official arms-crossed) layers & layout.json."""
    draws_a = filter_body_draws(ev.collect_draws({"arm_type": 0, "face_cheek": 0})[0])
    draws_b = filter_body_draws(ev.collect_draws({"arm_type": 1, "face_cheek": 0})[0])
    skin_dir = ensure_dir(REPO_ROOT / "03_RGBA_Layers" / skin_id)
    # Remove any legacy body PNGs from earlier non-E-mote splits
    for old_png in skin_dir.glob("*.png"):
        old_png.unlink()

    # Shared lower body & tie & upper collar (identical between Pose A and Pose B!)
    def is_leg_r(it): return "追加パーツプレーン_le22/" in it["path"]
    def is_leg_l(it): return "追加パーツプレーン_le21/" in it["path"]
    def is_shorts(it): return it["path"].endswith("/■下半身")
    def is_tie(it): return "追加パーツベル揺れプレーン_le53" in it["path"]
    def is_collar_front(it):
        z_cut = 62.5 if is_labcoat else 76.5
        return "首_le" in it["path"] and it["z"] > z_cut and "arm_type_" not in it["path"]
    def is_shared_special(it):
        return is_leg_r(it) or is_leg_l(it) or is_shorts(it) or is_tie(it) or is_collar_front(it)

    leg_r_items = [it for it in draws_a if is_leg_r(it)]
    leg_l_items = [it for it in draws_a if is_leg_l(it)]
    shorts_items = [it for it in draws_a if is_shorts(it)]
    tie_items = [it for it in draws_a if is_tie(it)]
    collar_items = [it for it in draws_a if is_collar_front(it)]

    # Split Pose A and Pose B strictly along E-mote Z boundaries (back -> legs/shorts -> shirt -> tie -> collar -> front)
    z_back_cut = 52.5 if is_labcoat else 56.5
    z_front_cut = 65.0 if is_labcoat else 76.5

    def split_pose(draws, is_pose_b: bool):
        rem = [it for it in draws if not is_shared_special(it)]
        back = [it for it in rem if it["z"] < z_back_cut]
        # In Casual Pose B, icon 0209 (z=95, bm=19) is the crossed-arm cast shadow ONTO the white shirt!
        shirt = [
            it for it in rem
            if (z_back_cut <= it["z"] <= z_front_cut)
            or (not is_labcoat and is_pose_b and it["icon"] == "0209" and it["bm"] == 19)
        ]
        front = [
            it for it in rem
            if it["z"] > z_front_cut
            and not (not is_labcoat and is_pose_b and it["icon"] == "0209" and it["bm"] == 19)
        ]
        return back, shirt, front

    pose_a_back, pose_a_shirt, pose_a_front = split_pose(draws_a, is_pose_b=False)
    pose_b_back, pose_b_shirt, pose_b_front = split_pose(draws_b, is_pose_b=True)

    print(
        f"[{skin_id}] E-mote native split: legR={len(leg_r_items)} legL={len(leg_l_items)} "
        f"shorts={len(shorts_items)} tie={len(tie_items)} collar={len(collar_items)} | "
        f"PoseA(back={len(pose_a_back)}, shirt={len(pose_a_shirt)}, front={len(pose_a_front)}) | "
        f"PoseB(back={len(pose_b_back)}, shirt={len(pose_b_shirt)}, front={len(pose_b_front)})"
    )

    body_files = {
        "legwear leg-r.png": render_body_canvas(ev, leg_r_items),
        "legwear leg-l.png": render_body_canvas(ev, leg_l_items),
        "bottomwear shorts.png": render_body_canvas(ev, shorts_items),
        "neckwear tie.png": render_body_canvas(ev, tie_items),
        "topwear collar.png": render_body_canvas(ev, collar_items),
        "poseA back.png": render_body_canvas(ev, pose_a_back),
        "poseA shirt.png": render_body_canvas(ev, pose_a_shirt),
        "poseA front.png": render_body_canvas(ev, pose_a_front),
        "poseB back.png": render_body_canvas(ev, pose_b_back),
        "poseB shirt.png": render_body_canvas(ev, pose_b_shirt),
        "poseB front.png": render_body_canvas(ev, pose_b_front),
    }
    for fn, im in body_files.items():
        im.save(skin_dir / fn)

    full_rect = {"left": 0.0, "top": 0.0, "width": float(CANVAS_W), "height": float(CANVAS_H)}
    var_pose_a = {"type": "toggle", "parameter": "ParamPoseRelaxed"}
    var_pose_b = {"type": "toggle", "parameter": "ParamPoseCrossed"}

    def entry(name, rel_path, w, h, rect, group, tags, variant=None):
        e = {
            "name": name,
            "image": {"path": rel_path, "width": w, "height": h},
            "rect": rect,
            "group": group,
            "opacity": 1.0,
            "visible": True,
            "tags": tags,
        }
        if variant:
            e["variant"] = variant
        return e

    # Draw order strictly following official E-mote back-to-front Z-depth!
    layers = [
        # 1. Back hair (3-part physics)
        entry("back hair base", "../hair_back_reboot/back_hair_base.png", CANVAS_W, CANVAS_H, full_rect, "hair_back", ["hair", "back"]),
        entry("back hair-r", "../hair_back_reboot/back_hair_r.png", CANVAS_W, CANVAS_H, full_rect, "hair_back", ["hair", "back", "right"]),
        entry("back hair-l", "../hair_back_reboot/back_hair_l.png", CANVAS_W, CANVAS_H, full_rect, "hair_back", ["hair", "back", "left"]),
        # 2. Jacket/Labcoat back drape (behind legs & torso) — Pose A & Pose B switch
        entry("topwear poseA-back", f"../{skin_id}/poseA back.png", CANVAS_W, CANVAS_H, full_rect, "body/outfit", ["outfit", "back"], var_pose_a),
        entry("topwear poseB-back", f"../{skin_id}/poseB back.png", CANVAS_W, CANVAS_H, full_rect, "body/outfit", ["outfit", "back"], var_pose_b),
        # 3. Shared legs & shorts
        entry("legwear leg-r", f"../{skin_id}/legwear leg-r.png", CANVAS_W, CANVAS_H, full_rect, "body/legs", ["leg", "right"]),
        entry("legwear leg-l", f"../{skin_id}/legwear leg-l.png", CANVAS_W, CANVAS_H, full_rect, "body/legs", ["leg", "left"]),
        entry("bottomwear shorts", f"../{skin_id}/bottomwear shorts.png", CANVAS_W, CANVAS_H, full_rect, "body/outfit", ["outfit", "bottom"]),
        # 4. Neck behind shirt collar, then Pose A/B torso shirt, live-physics tie, and front collar wings
        entry("neck", "../head_reboot/neck.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head", ["neck"]),
        entry("topwear poseA-shirt", f"../{skin_id}/poseA shirt.png", CANVAS_W, CANVAS_H, full_rect, "body/outfit", ["outfit", "top"], var_pose_a),
        entry("topwear poseB-shirt", f"../{skin_id}/poseB shirt.png", CANVAS_W, CANVAS_H, full_rect, "body/outfit", ["outfit", "top"], var_pose_b),
        entry("neckwear tie", f"../{skin_id}/neckwear tie.png", CANVAS_W, CANVAS_H, full_rect, "body/outfit", ["outfit", "tie"]),
        entry("topwear collar", f"../{skin_id}/topwear collar.png", CANVAS_W, CANVAS_H, full_rect, "body/outfit", ["outfit", "top"]),
        # 5. Front jacket/labcoat & sleeves — Pose A (hanging) vs Pose B (official huke arms-crossed!)
        entry("topwear poseA-front", f"../{skin_id}/poseA front.png", CANVAS_W, CANVAS_H, full_rect, "body/outfit", ["outfit", "top"], var_pose_a),
        entry("topwear poseB-front", f"../{skin_id}/poseB front.png", CANVAS_W, CANVAS_H, full_rect, "body/outfit", ["outfit", "top"], var_pose_b),
    ]

    # 6. Shared 1024x1024 HD Official Re:Boot Head (GPU face-clipped blush/gloom/hair-shadow/tears!)
    layers += [
        entry("ear-r", "../head_reboot/ear_r.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head", ["ear", "right"]),
        entry("ear-l", "../head_reboot/ear_l.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head", ["ear", "left"]),
        entry("face", "../head_reboot/face.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head", ["face"]),
        entry("facedetail blush", "../head_reboot/facedetail_blush.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/expressions", ["face", "detail"], {"type": "toggle", "parameter": "ParamBlush"}),
        entry("facedetail gloom", "../head_reboot/facedetail_gloom.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/expressions", ["face", "detail"], {"type": "toggle", "parameter": "ParamGloom"}),
        entry("nose", "../head_reboot/nose.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head", ["nose"]),
        entry("eyewhite-r", "../head_reboot/eyewhite_r.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["eye", "white", "right"]),
        entry("eyewhite-l", "../head_reboot/eyewhite_l.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["eye", "white", "left"]),
        entry("irides-r", "../head_reboot/irides_r.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["eye", "iris", "right"]),
        entry("irides-l", "../head_reboot/irides_l.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["eye", "iris", "left"]),
        entry("eyelash-r", "../head_reboot/eyelash_r.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["eye", "lash", "right"]),
        entry("eyelash-l", "../head_reboot/eyelash_l.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["eye", "lash", "left"]),
        entry("eye close-r", "../head_reboot/eye_close_r.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["eye", "closed", "right"]),
        entry("eye close-l", "../head_reboot/eye_close_l.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["eye", "closed", "left"]),
        entry("facedetail tears", "../head_reboot/facedetail_tears.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/expressions", ["face", "detail"], {"type": "toggle", "parameter": "ParamTears"}),
        entry("eyebrow-r", "../head_reboot/eyebrow_r.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["brow", "right"]),
        entry("eyebrow-l", "../head_reboot/eyebrow_l.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/eyes", ["brow", "left"]),
        entry("mouth open", "../head_reboot/mouth_open.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/mouth", ["mouth", "open"]),
        entry("tooth-t", "../head_reboot/tooth_t.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/mouth", ["teeth", "upper"]),
        entry("tooth-b", "../head_reboot/tooth_b.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/mouth", ["teeth", "lower"]),
        entry("tongue", "../head_reboot/tongue.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/mouth", ["tongue"]),
        entry("mouth close", "../head_reboot/mouth_close.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/mouth", ["mouth", "closed"]),
        entry("front hair shadow", "../head_reboot/front_hair_shadow.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/hair_front", ["hair", "front"]),
        entry("front hair side-r", "../head_reboot/front_hair_side_r.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/hair_front", ["hair", "front", "right"]),
        entry("front hair side-l", "../head_reboot/front_hair_side_l.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/hair_front", ["hair", "front", "left"]),
        entry("front hair bangs", "../head_reboot/front_hair_bangs.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/hair_front", ["hair", "front"]),
        entry("facedetail sweat", "../head_reboot/facedetail_sweat.png", HEAD_SIZE, HEAD_SIZE, HEAD_RECT, "head/expressions", ["face", "detail"], {"type": "toggle", "parameter": "ParamSweat"}),
    ]

    layout = {
        "format": "psd2live-layout",
        "version": 1,
        "name": f"Kurisu_{skin_id}",
        "canvas": {"width": CANVAS_W, "height": CANVAS_H},
        "groups": [
            {"path": "hair_back", "visible": True, "opacity": 1.0},
            {"path": "body", "visible": True, "opacity": 1.0},
            {"path": "body/legs", "visible": True, "opacity": 1.0},
            {"path": "body/outfit", "visible": True, "opacity": 1.0},
            {"path": "head", "visible": True, "opacity": 1.0},
            {"path": "head/eyes", "visible": True, "opacity": 1.0},
            {"path": "head/mouth", "visible": True, "opacity": 1.0},
            {"path": "head/expressions", "visible": True, "opacity": 1.0},
            {"path": "head/hair_front", "visible": True, "opacity": 1.0},
        ],
        "layers": layers,
    }
    (skin_dir / "layout.json").write_text(json.dumps(layout, indent=2, ensure_ascii=False), encoding="utf-8")

    # Render BOTH Pose A and Pose B full-body QA previews + crisp 256x256 upper-body skin thumbnail!
    qa_dir = ensure_dir(EMOTE_BASE / "qa_reboot_layers")
    ew_r = Image.open(REPO_ROOT / "03_RGBA_Layers/head_reboot/eyewhite_r.png").convert("RGBA")
    ew_l = Image.open(REPO_ROOT / "03_RGBA_Layers/head_reboot/eyewhite_l.png").convert("RGBA")
    face_m = Image.open(REPO_ROOT / "03_RGBA_Layers/head_reboot/face.png").convert("RGBA")
    skip_base = {"facedetail blush", "facedetail gloom", "eye close-r", "eye close-l", "facedetail tears", "mouth open", "tooth-t", "tooth-b", "tongue", "facedetail sweat"}

    comp_a = None
    for pose_opt in ("pose_a", "pose_b"):
        comp = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        for lyr in layers:
            if lyr["name"] in skip_base:
                continue
            var = lyr.get("variant")
            if var and var.get("parameter") == "ParamPoseRelaxed" and pose_opt != "pose_a":
                continue
            if var and var.get("parameter") == "ParamPoseCrossed" and pose_opt != "pose_b":
                continue
            p = (skin_dir / lyr["image"]["path"]).resolve()
            im = Image.open(p).convert("RGBA")
            if lyr["name"] == "irides-r":
                im = clip_to_mask(im, ew_r)
            elif lyr["name"] == "irides-l":
                im = clip_to_mask(im, ew_l)
            elif lyr["name"] == "front hair shadow":
                im = clip_to_mask(im, face_m)
            r = lyr["rect"]
            rw, rh = int(round(r["width"])), int(round(r["height"]))
            if im.size != (rw, rh):
                im = im.resize((rw, rh), Image.LANCZOS)
            comp.alpha_composite(im, (int(round(r["left"])), int(round(r["top"]))))
        bg = Image.new("RGBA", (CANVAS_W, CANVAS_H), (34, 38, 46, 255))
        bg.alpha_composite(comp)
        bg.resize((CANVAS_W // 2, CANVAS_H // 2), Image.LANCZOS).convert("RGB").save(qa_dir / f"full_qa_{skin_id}_{pose_opt}.png")
        if pose_opt == "pose_a":
            comp_a = comp

    # Save skin thumbnail (matching existing 256x256 thumbnails in 07_Desktop_App/public/thumbnails/!)
    thumb_crop = comp_a.crop((460, 120, 1204, 1050))
    thumb_bg = Image.new("RGBA", thumb_crop.size, (28, 32, 42, 255))
    thumb_bg.alpha_composite(thumb_crop)
    thumb_sq = Image.new("RGBA", (256, 256), (28, 32, 42, 255))
    sc = min(256 / thumb_bg.width, 256 / thumb_bg.height)
    tw, th = int(thumb_bg.width * sc), int(thumb_bg.height * sc)
    thumb_sq.alpha_composite(thumb_bg.resize((tw, th), Image.LANCZOS), ((256 - tw) // 2, 256 - th))
    thumb_out = REPO_ROOT / "07_Desktop_App/public/thumbnails" / f"{skin_id}.png"
    thumb_sq.convert("RGB").save(thumb_out)
    s02_dir = ensure_dir(REPO_ROOT / "02_Skins" / skin_id)
    thumb_sq.convert("RGB").save(s02_dir / "thumbnail.png")
    comp_a.save(s02_dir / "composite_rgba.png")
    print(f"[{skin_id}] Saved E-mote dual-pose layout.json ({len(layers)} layers), thumbnail, and Pose A/B QA renders!")


def main():
    global EMOTE_BASE
    parser = argparse.ArgumentParser(description="Build Re:Boot native Live2D RGBA layers from decompiled E-mote assets.")
    parser.add_argument("--emote-dir", type=Path, default=EMOTE_BASE, help="Directory containing ab_decomp/ and ab_labcoat_decomp/")
    args = parser.parse_args()
    EMOTE_BASE = args.emote_dir

    ev_ab = er.EmoteEvaluator(
        str(EMOTE_BASE / "ab_decomp/kurisu_ab.decompressed.json"),
        str(EMOTE_BASE / "ab_decomp/kurisu_ab.decompressed"),
    )
    ev_lc = er.EmoteEvaluator(
        str(EMOTE_BASE / "ab_labcoat_decomp/kurisu_ab_labcoat.decompressed.json"),
        str(EMOTE_BASE / "ab_labcoat_decomp/kurisu_ab_labcoat.decompressed"),
    )
    build_shared_head_and_backhair(ev_ab)
    build_body_skin(ev_ab, "Skin_08_Reboot_Default", is_labcoat=False)
    build_body_skin(ev_lc, "Skin_09_Reboot_LabCoat", is_labcoat=True)


if __name__ == "__main__":
    main()
