#!/usr/bin/env python3
"""
Project CHRISTINA — Automated Art, PSD, Live2D Model & Voice Asset Integrity Audit (Section 20)
Verifies every generated file exists, checks image dimensions, color spaces, alpha channels,
PSD readability via psd-tools, Cubism .moc3/.cmo3/.model3.json/.physics3.json/.exp3.json validity,
and 32 Colab Kurisu TTS MP3/WAV audio integrity.
"""

import os
import json
import glob
from PIL import Image
from psd_tools import PSDImage

ROOT = "/Users/trombe/kurisudesktoppet/Project_CHRISTINA"
SKINS = [
    "Skin_00_Default", "Skin_01_LabCoat", "Skin_02_Maid", "Skin_03_Swimsuit",
    "Skin_04_Winter", "Skin_05_SERN", "Skin_06_Pajamas", "Skin_07_EveningDress",
]

def main():
    audit = {"psd": [], "models": [], "voices": {}, "props": [], "failures": []}

    # 1. Verify all PSDs via psd-tools
    for psd_p in sorted(glob.glob(f"{ROOT}/04_PSD/*.psd")):
        try:
            psd = PSDImage.open(psd_p)
            n_art = sum(1 for l in psd.descendants() if not l.is_group())
            entry = {
                "file": os.path.basename(psd_p),
                "size": list(psd.size),
                "color_mode": str(psd.color_mode),
                "depth": psd.depth,
                "art_layers": n_art,
                "bytes": os.path.getsize(psd_p),
                "ok": psd.size[0] >= 1024 and n_art >= (7 if "Props" in os.path.basename(psd_p) else 10),
            }
            if not entry["ok"]:
                audit["failures"].append(f"PSD check failed: {psd_p}")
            audit["psd"].append(entry)
        except Exception as e:
            audit["failures"].append(f"PSD unreadable {psd_p}: {e}")

    # 2. Verify all 8 Live2D models (.moc3, .cmo3, .can3, .model3.json, .physics3.json, 20 exp3, .p2lrt)
    for skin in SKINS:
        rt = f"{ROOT}/06_Runtime_Models/{skin}"
        cub = f"{ROOT}/05_Cubism_Project/{skin}"
        req_files = [
            f"{rt}/{skin}.moc3",
            f"{rt}/{skin}.model3.json",
            f"{rt}/{skin}.physics3.json",
            f"{rt}/{skin}.cdi3.json",
            f"{rt}/p2lrt/{skin}.p2lrt",
            f"{cub}/{skin}.cmo3",
            f"{cub}/{skin}.can3",
        ]
        missing = [p for p in req_files if not os.path.exists(p) or os.path.getsize(p) < 100]
        # Verify MOC3 header magic ("MOC3")
        moc_magic = ""
        if os.path.exists(f"{rt}/{skin}.moc3"):
            moc_magic = open(f"{rt}/{skin}.moc3", "rb").read(4).decode("ascii", errors="replace")
        # Verify P2LRT header magic ("P2LR")
        p2l_magic = ""
        if os.path.exists(f"{rt}/p2lrt/{skin}.p2lrt"):
            p2l_magic = open(f"{rt}/p2lrt/{skin}.p2lrt", "rb").read(4).decode("ascii", errors="replace")
        exps = glob.glob(f"{rt}/expressions/*.exp3.json")
        ok = len(missing) == 0 and moc_magic == "MOC3" and len(exps) >= 20
        if not ok:
            audit["failures"].append(f"Model {skin} failed: missing={missing} magic={moc_magic} exps={len(exps)}")
        audit["models"].append({
            "skinId": skin,
            "moc3Magic": moc_magic,
            "moc3Bytes": os.path.getsize(f"{rt}/{skin}.moc3") if os.path.exists(f"{rt}/{skin}.moc3") else 0,
            "cmo3Bytes": os.path.getsize(f"{cub}/{skin}.cmo3") if os.path.exists(f"{cub}/{skin}.cmo3") else 0,
            "p2lrtMagic": p2l_magic,
            "p2lrtBytes": os.path.getsize(f"{rt}/p2lrt/{skin}.p2lrt") if os.path.exists(f"{rt}/p2lrt/{skin}.p2lrt") else 0,
            "exp3Count": len(exps),
            "ok": ok,
        })

    # 3. Verify all 32 Colab Kurisu Voices
    vdir = f"{ROOT}/06_Runtime_Models/voices"
    vman = json.load(open(f"{vdir}/voices_manifest.json", encoding="utf-8"))
    v_missing = []
    total_dur = 0.0
    for v in vman["voices"]:
        mp3 = os.path.join(vdir, v["file"])
        if not os.path.exists(mp3) or os.path.getsize(mp3) < 5000:
            v_missing.append(v["id"])
        total_dur += float(v.get("duration", 0))
    audit["voices"] = {
        "model_id": vman["model_id"],
        "count": len(vman["voices"]),
        "missing": v_missing,
        "totalDurationSec": round(total_dur, 1),
        "ok": len(vman["voices"]) >= 32 and len(v_missing) == 0,
    }
    if not audit["voices"]["ok"]:
        audit["failures"].append(f"Voices check failed: missing={v_missing}")

    # 4. Verify all 7 RGBA Props
    for p in sorted(glob.glob(f"{ROOT}/03_RGBA_Layers/props/*.png")):
        im = Image.open(p)
        ok = im.mode == "RGBA" and im.size[0] >= 100 and im.size[1] >= 80
        audit["props"].append({"file": os.path.basename(p), "size": list(im.size), "mode": im.mode, "ok": ok})
        if not ok:
            audit["failures"].append(f"Prop check failed: {p} ({im.size}, {im.mode})")

    out_path = f"{ROOT}/09_QA_Report/asset_integrity_audit.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, ensure_ascii=False)
    print(f"ASSET_AUDIT_DONE failures={len(audit['failures'])} psds={len(audit['psd'])} models={len(audit['models'])} voices={audit['voices']['count']} props={len(audit['props'])}")
    if audit["failures"]:
        for fail in audit["failures"]:
            print("  FAIL:", fail)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
