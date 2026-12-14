#!/usr/bin/env python3
"""
Upgrade all 8 classic skins (Skin_00_Default .. Skin_07_EveningDress) to:
  1. Official Steins;Gate Re:Boot native 1024x1024 HD Head (head_reboot/) & 3-part Back Hair (hair_back_reboot/)
  2. Clean Nano-Banana-3 repaired headless upper-body outfits (zero stray hair, zero shoulder gaps!)
  3. Official Re:Boot E-mote unified 2.5D body layer structure (zero broken detached arm/leg bone seams!)
"""
import argparse
import json
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
LAYERS_ROOT = ROOT / "03_RGBA_Layers"
DEFAULT_ART_DIR = Path(r"C:\Users\ROG\.gemini\antigravity\brain\90ae8e5c-351c-4ac9-a257-74fa2d6c3b55")
ART_DIR = DEFAULT_ART_DIR
QA_DIR = DEFAULT_ART_DIR / "scratch" / "upgraded_classic_qa"

CANVAS_W, CANVAS_H = 1664, 2496
CROP_X0, CROP_Y0, CROP_SZ = 320, 260, 1024

REPAIRED_MAP = {
    "Skin_00_Default": "skin_00_default_body_clean_1797265495678.jpg",
    "Skin_01_LabCoat": "skin_01_labcoat_body_clean_1797265421481.jpg",
    "Skin_02_Maid": "skin_02_maid_body_clean_1797265419387.jpg",
    "Skin_03_Swimsuit": "skin_03_swimsuit_body_repaired_1797265508098.jpg",
    "Skin_04_Winter": "skin_04_winter_repaired_1797265336441.jpg",
    "Skin_05_SERN": "skin_05_sern_body_repaired_1797265418858.jpg",
    "Skin_06_Pajamas": "skin_06_pajamas_repaired_1797265348438.jpg",
    "Skin_07_EveningDress": "skin_07_eveningdress_repaired_1797265344215.jpg",
}

# Read canonical Re:Boot head/backhair definitions directly from Skin_08_Reboot_Default/layout.json
R_DIR = LAYERS_ROOT / "Skin_08_Reboot_Default"
R_LAY = json.loads((R_DIR / "layout.json").read_text(encoding="utf-8"))
REBOOT_BACKHAIR_ENTRIES = [l for l in R_LAY["layers"] if l["group"] == "hair_back"]
REBOOT_NECK_ENTRY = next(l for l in R_LAY["layers"] if l["name"] == "neck")
REBOOT_HEAD_ENTRIES = [l for l in R_LAY["layers"] if l["group"].startswith("head") and l["name"] != "neck"]


def chroma_key_floodfill(rgb_img: Image.Image) -> Image.Image:
    """Flood-fill background removal from outer borders against flat teal #245A6E with soft antialiased edges."""
    if rgb_img.size != (CROP_SZ, CROP_SZ):
        rgb_img = rgb_img.resize((CROP_SZ, CROP_SZ), Image.LANCZOS)
    arr = np.array(rgb_img, dtype=np.float32)
    h, w, _ = arr.shape
    # Sample actual corner background color (handles subtle JPEG shift around #245A6E)
    corners = np.vstack([
        arr[:20, :20].reshape(-1, 3),
        arr[:20, -20:].reshape(-1, 3),
        arr[h // 2 - 20 : h // 2 + 20, :12].reshape(-1, 3),
        arr[h // 2 - 20 : h // 2 + 20, -12:].reshape(-1, 3),
    ])
    bg = np.median(corners, axis=0)
    dist = np.linalg.norm(arr - bg[None, None, :], axis=2)

    # Flood fill contiguous background pixels (dist < 38) from all 4 borders + armpit gaps
    bg_cand = dist < 38.0
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if bg_cand[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if bg_cand[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if bg_cand[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if bg_cand[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))
    # Also seed enclosed armpit pockets where pixels match bg very closely (dist < 14)
    tight_y, tight_x = np.where(dist < 14.0)
    for y, x in zip(tight_y[::4], tight_x[::4]):
        if not visited[y, x]:
            visited[y, x] = True
            q.append((int(y), int(x)))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and bg_cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # Build crisp antialiased alpha + teal edge despill
    fg_mask = (~visited).astype(np.float32)
    # Soften 1-pixel fringe where dist is between 32 and 62 adjacent to background
    bg_dil = np.array(Image.fromarray((visited * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    fringe = (~visited) & bg_dil & (dist < 68.0)
    alpha = fg_mask * 255.0
    alpha[fringe] = np.clip((dist[fringe] - 28.0) / 36.0 * 255.0, 0.0, 255.0)

    # Despill teal fringe on semi-transparent boundary pixels
    out_rgb = arr.copy()
    edge = (alpha > 0) & (alpha < 250)
    if np.any(edge):
        a_norm = np.clip(alpha[edge] / 255.0, 0.15, 1.0)[:, None]
        out_rgb[edge] = np.clip((arr[edge] - (1.0 - a_norm) * bg[None, :]) / a_norm, 0, 255)

    rgba = np.dstack([out_rgb, alpha]).astype(np.uint8)
    # Remove tiny disconnected chroma-key specks (< 350 px) outside the main body
    fg = rgba[:, :, 3] > 10
    seen = np.zeros((h, w), dtype=bool)
    for sy in range(h):
        xs_row = np.where(fg[sy] & (~seen[sy]))[0]
        for sx in xs_row:
            if seen[sy, sx]:
                continue
            comp = []
            cq = deque([(sy, int(sx))])
            seen[sy, sx] = True
            while cq:
                cy, cx = cq.popleft()
                comp.append((cy, cx))
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and fg[ny, nx]:
                        seen[ny, nx] = True
                        cq.append((ny, nx))
            if len(comp) < 350:
                for cy, cx in comp:
                    rgba[cy, cx, 3] = 0
    return Image.fromarray(rgba, "RGBA")


def build_centered_classic_neck() -> dict:
    """Create a centered anatomical neck derived from official Re:Boot neck.png aligned to classic body cx=831."""
    src_im = Image.open(LAYERS_ROOT / "head_reboot" / "neck.png").convert("RGBA")
    r = REBOOT_NECK_ENTRY["rect"]
    placed = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    placed.alpha_composite(
        src_im.resize((int(round(r["width"])), int(round(r["height"]))), Image.LANCZOS),
        (int(round(r["left"])), int(round(r["top"]))),
    )
    # Crop the official neck (x=818..906, y=356..498), scale horizontally 0.86 to match classic neck width (~72px),
    # and center at cx=831 so nothing ever sticks out behind the right ear during max head turn!
    nb = placed.getbbox()
    cropped = placed.crop(nb)
    nw = int(round(cropped.width * 0.84))
    nh = cropped.height
    scaled = cropped.resize((nw, nh), Image.LANCZOS)

    out = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    dst_x = int(round(831 - nw / 2.0))
    dst_y = nb[1]
    out.alpha_composite(scaled, (dst_x, dst_y))

    # Extend the lower neck column smoothly down to y=540 behind the collar so no gap opens when tilting/turning!
    arr = np.array(out)
    ref_row = arr[462].copy()  # clean full-width row of official neck skin + dark outline
    ref_xs = np.where(ref_row[:, 3] > 20)[0]
    if len(ref_xs) > 10:
        for y in range(463, 540):
            # Keep existing official pixels where opaque, fill behind/below with smooth neck continuation
            cur_a = arr[y, :, 3:4].astype(np.float32) / 255.0
            fade = 1.0 if y < 522 else max(0.0, (540.0 - y) / 18.0)
            fill_row = ref_row.copy().astype(np.float32)
            fill_row[:, 3] *= fade
            # Composite existing official neck over continuation
            fa = fill_row[:, 3:4] / 255.0
            oa = np.clip(cur_a + fa * (1.0 - cur_a), 0.0, 1.0)
            nz = oa[:, 0] > 1e-4
            rgb = np.zeros((CANVAS_W, 3), dtype=np.float32)
            rgb[nz] = (arr[y, nz, :3] * cur_a[nz] + fill_row[nz, :3] * fa[nz] * (1.0 - cur_a[nz])) / oa[nz]
            arr[y, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
            arr[y, :, 3] = np.clip(oa[:, 0] * 255.0, 0, 255).astype(np.uint8)

    out_path = LAYERS_ROOT / "head_reboot" / "neck_classic.png"
    Image.fromarray(arr, "RGBA").save(out_path)
    return {
        "name": "neck",
        "image": {"path": "../head_reboot/neck_classic.png", "width": CANVAS_W, "height": CANVAS_H},
        "rect": {"left": 0.0, "top": 0.0, "width": float(CANVAS_W), "height": float(CANVAS_H)},
        "group": "head",
        "opacity": 1.0,
        "visible": True,
        "tags": ["neck"],
    }


CLASSIC_NECK_ENTRY = build_centered_classic_neck()


def load_placed(skin_dir: Path, lyr: dict):
    p = (skin_dir / lyr["image"]["path"]).resolve()
    im = Image.open(p).convert("RGBA")
    r = lyr["rect"]
    rw, rh = int(round(r["width"])), int(round(r["height"]))
    if im.size != (rw, rh):
        im = im.resize((rw, rh), Image.LANCZOS)
    return im, (int(round(r["left"])), int(round(r["top"])))


def clean_sern_leg_sliver(im: Image.Image) -> Image.Image:
    """Remove exterior white background slivers & stray floor specks between Skin_05_SERN's boots/calves."""
    arr = np.array(im)
    h, w, _ = arr.shape
    y0, y1 = 1650, min(h, 2485)
    x0, x1 = 720, 940
    sub = arr[y0:y1, x0:x1]
    sh, sw, _ = sub.shape
    r = sub[:, :, 0].astype(np.int32)
    g = sub[:, :, 1].astype(np.int32)
    b = sub[:, :, 2].astype(np.int32)
    a = sub[:, :, 3]

    # Candidate exterior white/light-gray background pixels (stopped by dark stocking/sneaker outlines)
    is_light_bg = (a > 0) & (r > 170) & (g > 170) & (b > 170) & (np.abs(r - b) < 28) & (np.abs(r - g) < 24)
    # Seed flood fill from transparent pixels in the inner gap (x=735..925 -> local 15..205)
    trans = a < 15
    visited = np.zeros((sh, sw), dtype=bool)
    q = deque()
    for ly in range(sh):
        for lx in range(15, min(sw - 15, 205)):
            if is_light_bg[ly, lx]:
                # Adjacent to transparent pixel -> exterior light background!
                if (
                    (ly > 0 and trans[ly - 1, lx])
                    or (ly + 1 < sh and trans[ly + 1, lx])
                    or (lx > 0 and trans[ly, lx - 1])
                    or (lx + 1 < sw and trans[ly, lx + 1])
                ):
                    visited[ly, lx] = True
                    q.append((ly, lx))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < sh and 0 <= nx < sw and not visited[ny, nx] and is_light_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # Also clear 1px bright anti-aliased halo touching erased exterior white strips
    erased_dil = np.array(Image.fromarray((visited * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    halo = (~visited) & erased_dil & (a > 0) & (r > 155) & (g > 155) & (b > 155) & (np.abs(r - b) < 30)
    sub[visited | halo, 3] = 0
    arr[y0:y1, x0:x1] = sub

    # Remove tiny disconnected stray floor specks (< 800 px) in lower canvas while preserving the full leg
    fg = arr[:, :, 3] > 10
    seen = np.zeros((h, w), dtype=bool)
    for sy in range(y0, y1):
        xs_row = np.where(fg[sy] & (~seen[sy]))[0]
        for sx in xs_row:
            if seen[sy, sx]:
                continue
            comp = []
            cq = deque([(sy, int(sx))])
            seen[sy, sx] = True
            while cq:
                cy, cx = cq.popleft()
                comp.append((cy, cx))
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and fg[ny, nx]:
                        seen[ny, nx] = True
                        cq.append((ny, nx))
            if len(comp) < 800:
                for cy, cx in comp:
                    arr[cy, cx, 3] = 0
    return Image.fromarray(arr, "RGBA")


def clip_to_mask(img: Image.Image, mask_img: Image.Image) -> Image.Image:
    a = np.array(img, dtype=np.float32)
    m = np.array(mask_img, dtype=np.float32)[:, :, 3] / 255.0
    a[:, :, 3] *= m
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def upgrade_skin(sid: str):
    sdir = LAYERS_ROOT / sid
    lay = json.loads((sdir / "layout.json").read_text(encoding="utf-8"))

    # 1. Load & composite existing full-body layers cleanly by semantic group (legs, bottom, upper)
    orig_body_full = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    leg_r_canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    leg_l_canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    bottom_canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    upper_orig_canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    head_acc_layers = []

    for l in lay["layers"]:
        nm = l["name"]
        grp = l["group"]
        if grp == "hair_back" or (grp.startswith("head") and nm != "headwear maid-band"):
            continue
        if nm == "headwear maid-band":
            head_acc_layers.append(l)
            continue
        im, pos = load_placed(sdir, l)
        if sid == "Skin_05_SERN" and grp == "body/legs":
            im = clean_sern_leg_sliver(im)
        orig_body_full.alpha_composite(im, pos)
        if grp == "body/legs":
            if nm.endswith("-r"):
                leg_r_canvas.alpha_composite(im, pos)
            else:
                leg_l_canvas.alpha_composite(im, pos)
        elif nm.startswith("bottomwear"):
            bottom_canvas.alpha_composite(im, pos)
        else:
            upper_orig_canvas.alpha_composite(im, pos)

    # 2. Extract Nano Banana 3 repaired upper body -> seamless RGBA blended cleanly into full body!
    rep_jpg = ART_DIR / REPAIRED_MAP[sid]
    rep_rgba = chroma_key_floodfill(Image.open(rep_jpg).convert("RGB"))

    # For Skin_07_EveningDress, trim the small brown hair tips Nano Banana drew behind the waist (y_local > 480)
    if sid == "Skin_07_EveningDress":
        rarr = np.array(rep_rgba)
        # Keep only pixels that belong to original body mask below y_local=470 (y_full=730), dilated slightly
        orig_crop_a = np.array(orig_body_full.crop((CROP_X0, CROP_Y0, CROP_X0 + CROP_SZ, CROP_Y0 + CROP_SZ)))[:, :, 3]
        orig_dil = np.array(Image.fromarray(orig_crop_a).filter(ImageFilter.MaxFilter(11))) > 15
        # Remove brown-orange hair pixels outside orig_dil for y_local >= 420
        sub_r, sub_g, sub_b = rarr[:, :, 0].astype(int), rarr[:, :, 1].astype(int), rarr[:, :, 2].astype(int)
        is_brown_hair = (sub_r > sub_b + 15) & (sub_r < 175) & (sub_g < 105)
        ys_grid = np.arange(CROP_SZ)[:, None]
        kill = (ys_grid >= 420) & (~orig_dil) & is_brown_hair
        rarr[kill, 3] = 0
        rep_rgba = Image.fromarray(rarr, "RGBA")

    # Place repaired upper body into full 1664x2496 upper canvas with smooth top neck feather & lower feather
    rep_full = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    rep_full.paste(rep_rgba, (CROP_X0, CROP_Y0))

    rep_arr = np.array(rep_full, dtype=np.float32)

    # Harmonize exposed neck skin tone on open-neck skins (Skin_03_Swimsuit, Skin_06_Pajamas)
    # so the transition from official Re:Boot neck (RGB ~235,212,190) to collarbone is 100% seamless!
    if sid in ("Skin_03_Swimsuit", "Skin_06_Pajamas"):
        ny0, ny1 = 468, (592 if sid == "Skin_03_Swimsuit" else 532)
        nx0, nx1 = 770, 895
        sub = rep_arr[ny0:ny1, nx0:nx1]
        sr, sg, sb, sa = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2], sub[:, :, 3]
        # Target only pinkish/shaded neck skin pixels (avoid dark lineart & bright white fabric)
        skin_m = (sa > 30) & (sr > 145) & (sg > 105) & (sb > 95) & ((sr - sb) > 22)
        if sid == "Skin_03_Swimsuit":
            # Smoothly fade skin warmth correction from top (y=468..555 full) to collarbone (y=592 zero)
            yt = np.linspace(1.0, 0.0, ny1 - ny0, dtype=np.float32)[:, None]
            yt = np.clip(yt * 1.45, 0.0, 1.0)
            # Lift pinkish neck shadow toward warm Re:Boot cream skin (~235, 212, 190)
            target_r = np.clip(sr * 1.08 + 6.0, 0, 248)
            target_g = np.clip(sg * 1.21 + 5.0, 0, 224)
            target_b = np.clip(sb * 1.19 + 4.0, 0, 206)
        else:
            yt = np.linspace(1.0, 0.0, ny1 - ny0, dtype=np.float32)[:, None]
            target_r = np.clip(sr * 1.08 + 4.0, 0, 244)
            target_g = np.clip(sg * 1.20 + 4.0, 0, 220)
            target_b = np.clip(sb * 1.18 + 3.0, 0, 202)
        w_tint = yt * skin_m.astype(np.float32)
        sub[:, :, 0] = sr * (1.0 - w_tint) + target_r * w_tint
        sub[:, :, 1] = sg * (1.0 - w_tint) + target_g * w_tint
        sub[:, :, 2] = sb * (1.0 - w_tint) + target_b * w_tint
        rep_arr[ny0:ny1, nx0:nx1] = sub

    orig_u_arr = np.array(upper_orig_canvas, dtype=np.float32)
    yy = np.arange(CANVAS_H, dtype=np.float32)[:, None]

    # Smooth top feather across y=470..494 so official Re:Boot neck transitions smoothly into collar/neck
    upper_out = np.zeros((CANVAS_H, CANVAS_W, 4), dtype=np.float32)
    w_rep = np.zeros((CANVAS_H, 1), dtype=np.float32)
    top_fade = (yy >= 470) & (yy < 494)
    w_rep[top_fade] = (yy[top_fade] - 470.0) / 24.0
    w_rep[(yy >= 494) & (yy <= 1140)] = 1.0
    fade = (yy > 1140) & (yy < 1255)
    w_rep[fade] = 1.0 - (yy[fade] - 1140.0) / 115.0
    w_orig = 1.0 - w_rep
    w_orig[yy < 1140] = 0.0  # NEVER bring back chopped old hair stubs above y=1140!

    # Premultiplied blend between rep_arr and orig_u_arr
    ra = (rep_arr[:, :, 3:4] / 255.0) * w_rep[:, :, None]
    oa = (orig_u_arr[:, :, 3:4] / 255.0) * w_orig[:, :, None]
    out_a = np.clip(ra + oa, 0.0, 1.0)
    nz = out_a[:, :, 0] > 1e-4
    out_rgb = np.zeros((CANVAS_H, CANVAS_W, 3), dtype=np.float32)
    out_rgb[nz] = (rep_arr[nz, :3] * ra[nz] + orig_u_arr[nz, :3] * oa[nz]) / out_a[nz]
    upper_out[:, :, :3] = np.clip(out_rgb, 0, 255)
    upper_out[:, :, 3] = np.clip(out_a[:, :, 0] * 255.0, 0, 255)
    upper_unified = Image.fromarray(upper_out.astype(np.uint8), "RGBA")

    # Re-align Skin_02_Maid headdress cleanly onto the crown of head_reboot/ (idempotent!)
    headdress_img = None
    if head_acc_layers:
        hl = head_acc_layers[0]
        raw_hd, _ = load_placed(sdir, hl)
        if int(hl["image"].get("width", 0)) == CANVAS_W and int(hl["image"].get("height", 0)) == CANVAS_H:
            headdress_img = raw_hd
        else:
            hb = raw_hd.getbbox()
            if hb:
                cropped_hd = raw_hd.crop(hb)
                nw = int(round(cropped_hd.width * 0.90))
                nh = int(round(cropped_hd.height * 0.90))
                resized_hd = cropped_hd.resize((nw, nh), Image.LANCZOS)
                headdress_img = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
                nx = int(round(826 - nw / 2.0))
                ny = int(round(hb[1] + 24))
                headdress_img.alpha_composite(resized_hd, (nx, ny))

    # 3. Clean old legacy fragmented body PNGs in skin_dir and write crisp E-mote-native body layers!
    for old_p in sdir.glob("*.png"):
        old_p.unlink()

    full_rect = {"left": 0.0, "top": 0.0, "width": float(CANVAS_W), "height": float(CANVAS_H)}
    def entry(name, rel_path, group, tags):
        return {
            "name": name,
            "image": {"path": rel_path, "width": CANVAS_W, "height": CANVAS_H},
            "rect": full_rect,
            "group": group,
            "opacity": 1.0,
            "visible": True,
            "tags": tags,
        }

    # Save clean unified E-mote layers
    body_layers = []
    if leg_r_canvas.getbbox():
        leg_r_canvas.save(sdir / "legwear leg-r.png")
        body_layers.append(entry("legwear leg-r", f"../{sid}/legwear leg-r.png", "body/legs", ["leg", "right"]))
    if leg_l_canvas.getbbox():
        leg_l_canvas.save(sdir / "legwear leg-l.png")
        body_layers.append(entry("legwear leg-l", f"../{sid}/legwear leg-l.png", "body/legs", ["leg", "left"]))
    if bottom_canvas.getbbox():
        bottom_canvas.save(sdir / "bottomwear lower.png")
        body_layers.append(entry("bottomwear lower", f"../{sid}/bottomwear lower.png", "body/outfit", ["outfit", "bottom"]))

    # Neck sits right behind upper collar, then unified upper torso+arms+jacket!
    upper_unified.save(sdir / "topwear outfit.png")

    layers = []
    layers.extend(REBOOT_BACKHAIR_ENTRIES)
    layers.extend(body_layers)
    layers.append(CLASSIC_NECK_ENTRY)
    layers.append(entry("topwear outfit", f"../{sid}/topwear outfit.png", "body/outfit", ["outfit", "top"]))
    layers.extend(REBOOT_HEAD_ENTRIES)

    groups = [
        {"path": "hair_back", "visible": True, "opacity": 1.0},
        {"path": "body", "visible": True, "opacity": 1.0},
        {"path": "body/legs", "visible": True, "opacity": 1.0},
        {"path": "body/outfit", "visible": True, "opacity": 1.0},
        {"path": "head", "visible": True, "opacity": 1.0},
        {"path": "head/eyes", "visible": True, "opacity": 1.0},
        {"path": "head/mouth", "visible": True, "opacity": 1.0},
        {"path": "head/expressions", "visible": True, "opacity": 1.0},
        {"path": "head/hair_front", "visible": True, "opacity": 1.0},
    ]

    if headdress_img is not None:
        headdress_img.save(sdir / "headwear maid-band.png")
        groups.append({"path": "head/accessories", "visible": True, "opacity": 1.0})
        layers.append(entry("headwear maid-band", f"../{sid}/headwear maid-band.png", "head/accessories", ["head", "accessory"]))

    new_layout = {
        "format": "psd2live-layout",
        "version": 1,
        "name": f"Kurisu_{sid}",
        "canvas": {"width": CANVAS_W, "height": CANVAS_H},
        "groups": groups,
        "layers": layers,
    }
    (sdir / "layout.json").write_text(json.dumps(new_layout, indent=2, ensure_ascii=False), encoding="utf-8")

    # 4. Render composite QA preview + update crisp 256x256 thumbnail!
    skip_default = {"facedetail blush", "facedetail gloom", "eye close-r", "eye close-l", "facedetail tears", "mouth open", "tooth-t", "tooth-b", "tongue", "facedetail sweat"}
    ew_r = Image.open(LAYERS_ROOT / "head_reboot/eyewhite_r.png").convert("RGBA")
    ew_l = Image.open(LAYERS_ROOT / "head_reboot/eyewhite_l.png").convert("RGBA")
    face_m = Image.open(LAYERS_ROOT / "head_reboot/face.png").convert("RGBA")

    comp = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    for lyr in layers:
        if lyr["name"] in skip_default:
            continue
        p = (sdir / lyr["image"]["path"]).resolve()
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

    # Save 256x256 thumbnail
    thumb_crop = comp.crop((460, 120, 1204, 1050))
    thumb_bg = Image.new("RGBA", thumb_crop.size, (28, 32, 42, 255))
    thumb_bg.alpha_composite(thumb_crop)
    thumb_sq = Image.new("RGBA", (256, 256), (28, 32, 42, 255))
    sc = min(256 / thumb_bg.width, 256 / thumb_bg.height)
    tw, th = int(thumb_bg.width * sc), int(thumb_bg.height * sc)
    thumb_sq.alpha_composite(thumb_bg.resize((tw, th), Image.LANCZOS), ((256 - tw) // 2, 256 - th))
    thumb_sq.convert("RGB").save(ROOT / "07_Desktop_App/public/thumbnails" / f"{sid}.png")
    s02 = ROOT / "02_Skins" / sid
    s02.mkdir(parents=True, exist_ok=True)
    thumb_sq.convert("RGB").save(s02 / "thumbnail.png")
    print(f"[{sid}] Upgraded to official Re:Boot head + E-mote layout ({len(layers)} layers) + thumbnail!")
    return comp


def main():
    global ART_DIR, QA_DIR
    parser = argparse.ArgumentParser(description="Upgrade classic skins to official Re:Boot HD head + E-mote layout")
    parser.add_argument("--repaired-dir", type=Path, default=DEFAULT_ART_DIR, help="Directory with Nano Banana repaired upper-body sprites")
    parser.add_argument("--qa-dir", type=Path, default=QA_DIR, help="Output directory for QA contact sheets")
    args = parser.parse_args()
    ART_DIR = args.repaired_dir
    QA_DIR = args.qa_dir
    QA_DIR.mkdir(parents=True, exist_ok=True)

    cols, rows = 4, 2
    cw, ch = 416, 624
    ncw, nch = 400, 440
    sheet = Image.new("RGB", (cols * cw, rows * (ch + 28)), (24, 28, 36))
    neck_sheet = Image.new("RGB", (cols * ncw, rows * (nch + 28)), (24, 28, 36))
    dr = ImageDraw.Draw(sheet)
    ndr = ImageDraw.Draw(neck_sheet)

    for idx, sid in enumerate(REPAIRED_MAP.keys()):
        comp = upgrade_skin(sid)
        bg = Image.new("RGBA", (CANVAS_W, CANVAS_H), (34, 38, 46, 255))
        bg.alpha_composite(comp)
        r, c = divmod(idx, cols)
        sheet.paste(bg.resize((cw, ch), Image.LANCZOS).convert("RGB"), (c * cw, r * (ch + 28)))
        dr.rectangle([c * cw, r * (ch + 28) + ch, (c + 1) * cw, (r + 1) * (ch + 28)], fill=(12, 14, 20))
        dr.text((c * cw + 8, r * (ch + 28) + ch + 6), sid, fill=(255, 210, 120))

        crop = bg.crop((432, 100, 1232, 980)).resize((ncw, nch), Image.LANCZOS).convert("RGB")
        neck_sheet.paste(crop, (c * ncw, r * (nch + 28)))
        ndr.rectangle([c * ncw, r * (nch + 28) + nch, (c + 1) * ncw, (r + 1) * (nch + 28)], fill=(12, 14, 20))
        ndr.text((c * ncw + 8, r * (nch + 28) + nch + 6), sid, fill=(255, 210, 120))

    sheet.save(QA_DIR / "upgraded_8_skins_full.png")
    neck_sheet.save(QA_DIR / "upgraded_8_skins_neck_zoom.png")
    print("Saved QA sheets to", QA_DIR)


if __name__ == "__main__":
    main()
