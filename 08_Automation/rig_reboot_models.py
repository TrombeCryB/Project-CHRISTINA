#!/usr/bin/env python3
"""
Cross-platform PSD2Live 3.13.2 MCP Rigging & Export Pipeline for Steins;Gate Re:Boot Native Skins
(Skin_08_Reboot_Default & Skin_09_Reboot_LabCoat).
Works identically on Windows x64 and macOS ARM64 (Apple Silicon).
"""
import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE_DIR = ROOT / "08_Automation" / "p2l_mcp_store"
STAGE_ROOT = ROOT / "08_Automation" / "p2l_mcp_stage"
REBOOT_SKINS = ["Skin_08_Reboot_Default", "Skin_09_Reboot_LabCoat"]
CLASSIC_SKINS = [
    "Skin_00_Default",
    "Skin_01_LabCoat",
    "Skin_02_Maid",
    "Skin_03_Swimsuit",
    "Skin_04_Winter",
    "Skin_05_SERN",
    "Skin_06_Pajamas",
    "Skin_07_EveningDress",
]
ALL_SKINS = CLASSIC_SKINS + REBOOT_SKINS

EXPRESSION_SPECS = {
    "Neutral": {"ParamEyeLOpen": 0.96, "ParamEyeROpen": 0.96, "ParamMouthForm": 0.0, "ParamCheek": 0.0, "ParamGloom": 0.0},
    "Thinking": {"ParamEyeLOpen": 0.84, "ParamEyeROpen": 0.84, "ParamBrowLY": 0.12, "ParamBrowRY": -0.22, "ParamBrowRAngle": -0.25, "ParamMouthForm": -0.18},
    "Curious": {"ParamEyeLOpen": 1.08, "ParamEyeROpen": 1.08, "ParamBrowLY": 0.45, "ParamBrowRY": 0.35, "ParamMouthForm": 0.22, "ParamCheek": 0.1},
    "Confused": {"ParamEyeLOpen": 0.92, "ParamEyeROpen": 0.78, "ParamBrowLY": 0.35, "ParamBrowRY": -0.28, "ParamMouthForm": -0.35},
    "Surprised": {"ParamEyeLOpen": 1.22, "ParamEyeROpen": 1.22, "ParamBrowLY": 0.85, "ParamBrowRY": 0.85, "ParamMouthOpenY": 0.45, "ParamCheek": 0.2},
    "Annoyed": {"ParamEyeLOpen": 0.72, "ParamEyeROpen": 0.72, "ParamBrowLY": -0.45, "ParamBrowRY": -0.45, "ParamBrowLAngle": -0.6, "ParamBrowRAngle": -0.6, "ParamMouthForm": -0.58, "ParamGloom": 0.42},
    "Angry": {"ParamEyeLOpen": 0.88, "ParamEyeROpen": 0.88, "ParamBrowLY": -0.78, "ParamBrowRY": -0.78, "ParamBrowLAngle": -0.95, "ParamBrowRAngle": -0.95, "ParamMouthForm": -0.82, "ParamMouthOpenY": 0.25, "ParamGloom": 0.55},
    "Tsundere": {"ParamEyeLOpen": 0.86, "ParamEyeROpen": 0.86, "ParamBrowLY": -0.32, "ParamBrowLAngle": -0.45, "ParamMouthForm": -0.42, "ParamCheek": 0.85, "ParamBlush": 0.85},
    "Embarrassed": {"ParamEyeLOpen": 0.82, "ParamEyeROpen": 0.82, "ParamEyeLSmile": 0.15, "ParamEyeRSmile": 0.15, "ParamBrowLAngle": 0.52, "ParamBrowRAngle": 0.52, "ParamMouthForm": -0.22, "ParamCheek": 1.0, "ParamBlush": 1.0},
    "Smirk": {"ParamEyeLOpen": 0.86, "ParamEyeROpen": 0.94, "ParamEyeLSmile": 0.32, "ParamBrowLY": 0.25, "ParamBrowRY": -0.15, "ParamMouthForm": 0.65},
    "Smile": {"ParamEyeLOpen": 0.94, "ParamEyeROpen": 0.94, "ParamEyeLSmile": 0.52, "ParamEyeRSmile": 0.52, "ParamBrowLY": 0.22, "ParamBrowRY": 0.22, "ParamMouthForm": 0.72, "ParamCheek": 0.24},
    "Happy": {"ParamEyeLOpen": 0.82, "ParamEyeROpen": 0.82, "ParamEyeLSmile": 0.88, "ParamEyeRSmile": 0.88, "ParamBrowLY": 0.42, "ParamBrowRY": 0.42, "ParamMouthForm": 0.95, "ParamMouthOpenY": 0.3, "ParamCheek": 0.48},
    "Laugh": {"ParamEyeLOpen": 0.12, "ParamEyeROpen": 0.12, "ParamEyeLSmile": 1.0, "ParamEyeRSmile": 1.0, "ParamMouthForm": 1.0, "ParamMouthOpenY": 0.42, "ParamCheek": 0.62},
    "Sad": {"ParamEyeLOpen": 0.72, "ParamEyeROpen": 0.72, "ParamBrowLAngle": 0.75, "ParamBrowRAngle": 0.75, "ParamMouthForm": -0.68, "ParamGloom": 0.5},
    "Crying": {"ParamEyeLOpen": 0.62, "ParamEyeROpen": 0.62, "ParamBrowLAngle": 0.92, "ParamBrowRAngle": 0.92, "ParamMouthForm": -0.82, "ParamCheek": 0.42, "ParamGloom": 0.38, "ParamTears": 1.0},
    "Tired": {"ParamEyeLOpen": 0.52, "ParamEyeROpen": 0.52, "ParamBrowLY": -0.25, "ParamBrowRY": -0.25, "ParamMouthForm": -0.32, "ParamGloom": 0.48},
    "Sleepy": {"ParamEyeLOpen": 0.28, "ParamEyeROpen": 0.28, "ParamBrowLY": -0.18, "ParamBrowRY": -0.18, "ParamMouthForm": -0.1, "ParamMouthOpenY": 0.12, "ParamCheek": 0.18},
    "Disdain": {"ParamEyeLOpen": 0.56, "ParamEyeROpen": 0.56, "ParamBrowLY": -0.35, "ParamBrowLAngle": -0.52, "ParamMouthForm": -0.62, "ParamGloom": 0.65},
    "Focused": {"ParamEyeLOpen": 0.92, "ParamEyeROpen": 0.92, "ParamBrowLY": -0.22, "ParamBrowRY": -0.22, "ParamBrowLAngle": -0.35, "ParamBrowRAngle": -0.35, "ParamMouthForm": -0.12},
    "Determined": {"ParamEyeLOpen": 1.04, "ParamEyeROpen": 1.04, "ParamBrowLY": -0.32, "ParamBrowRY": -0.32, "ParamBrowLAngle": -0.55, "ParamBrowRAngle": -0.55, "ParamMouthForm": 0.18},
}


def find_p2l_bin(explicit_path: str | None) -> Path:
    if explicit_path:
        p = Path(explicit_path)
        if p.exists():
            return p
        raise FileNotFoundError(f"PSD2Live binary not found: {p}")
    candidates = [
        ROOT / "08_Automation/tools/PSD2Live.app/Contents/MacOS/PSD2Live",
        ROOT / "08_Automation/tools/PSD2Live-win/PSD2Live.exe",
    ]
    for c in candidates:
        if c.exists():
            return c
    raise FileNotFoundError("Could not find PSD2Live executable. Pass --p2l-bin <path>.")


class P2LMcpClient:
    def __init__(self, p2l_bin: Path, port=23895):
        self.p2l_bin = p2l_bin
        self.port = port
        self.token = secrets.token_hex(24)
        self.url = f"http://127.0.0.1:{port}/mcp"
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.sid = None
        self.req_id = 0
        self.proc = None

    def start(self):
        shutil.rmtree(STORE_DIR, ignore_errors=True)
        STORE_DIR.mkdir(parents=True, exist_ok=True)
        self.proc = subprocess.Popen(
            [
                str(self.p2l_bin),
                "mcp",
                "--port",
                str(self.port),
                "--token",
                self.token,
                "--store",
                str(STORE_DIR),
                "--profile",
                "core",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        last_err = None
        for _ in range(80):
            try:
                _, self.sid = self._rpc(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2025-03-26",
                            "capabilities": {},
                            "clientInfo": {"name": "christina-reboot-rig", "version": "2.1"},
                        },
                    }
                )
                break
            except Exception as e:
                last_err = e
                time.sleep(0.25)
        if not self.sid:
            self.stop()
            raise RuntimeError(f"PSD2Live MCP failed to start: {last_err}")
        self._rpc({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def stop(self):
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.communicate(timeout=5)
            except Exception:
                self.proc.kill()
            self.proc = None

    def _rpc(self, payload):
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.token}",
        }
        if self.sid:
            headers["Mcp-Session-Id"] = self.sid
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode("utf-8"), headers=headers)
        with self.opener.open(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8").strip()
            nsid = resp.headers.get("Mcp-Session-Id") or self.sid
            if not raw:
                return {}, nsid
            if "data:" in raw:
                for line in raw.splitlines():
                    if line.startswith("data:"):
                        return json.loads(line[5:].strip()), nsid
            return json.loads(raw), nsid

    def tool(self, name, arguments):
        self.req_id += 1
        resp, _ = self._rpc(
            {
                "jsonrpc": "2.0",
                "id": 100 + self.req_id,
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            }
        )
        if "error" in resp:
            raise RuntimeError(f"MCP RPC error in {name}: {resp['error']}")
        content = resp["result"]["content"][0]["text"]
        return json.loads(content)

    def inspect(self, scope="project", offset=0, limit=64):
        req = {"scope": scope}
        if scope in ("parameters", "layers", "objects"):
            req["offset"] = offset
            req["limit"] = limit
        res = self.tool("workspace_inspect", {"request": req})
        if not res.get("ok"):
            raise RuntimeError(f"workspace_inspect({scope}) failed: {res}")
        return res["data"]

    def call_op(self, operation, request, wait_ms=30000):
        args = {"operation": operation, "request": request}
        if wait_ms is not None:
            args["wait_ms"] = wait_ms
        res = self.tool("workspace_call", args)
        if not res.get("ok"):
            raise RuntimeError(f"op {operation} failed: {json.dumps(res, ensure_ascii=False)}")
        data = res.get("data", {})
        if isinstance(data, dict) and "id" in data and "terminal" in data:
            job_id = data["id"]
            while not data.get("terminal"):
                wres = self.tool("job", {"op": "wait", "request": {"id": job_id, "timeout_ms": 30000}})
                if not wres.get("ok"):
                    raise RuntimeError(f"job_wait({job_id}) failed: {wres}")
                data = wres["data"]
            if data.get("status") != "succeeded" and data.get("error"):
                raise RuntimeError(f"job {operation} ({job_id}) failed: {data.get('error')}")
            return data.get("result") or data
        return data


def unique_req_id(prefix):
    return f"{prefix}-{secrets.token_hex(6)}"


def collect_all_parameters(client):
    params = []
    offset = 0
    while True:
        d = client.inspect("parameters", offset=offset, limit=64)
        items = d.get("parameters") or d.get("items") or []
        params.extend(items)
        if len(items) < 64:
            break
        offset += 64
    return params


def collect_all_objects(client):
    objs = []
    offset = 0
    while True:
        d = client.inspect("objects", offset=offset, limit=64)
        items = d.get("objects") or d.get("items") or []
        objs.extend(items)
        if len(items) < 64:
            break
        offset += 64
    return objs


def stage_layout_for_import(skin_id):
    src_dir = ROOT / "03_RGBA_Layers" / skin_id
    src_layout = json.loads((src_dir / "layout.json").read_text(encoding="utf-8"))
    stage_dir = STAGE_ROOT / skin_id
    shutil.rmtree(stage_dir, ignore_errors=True)
    img_dir = stage_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    staged = json.loads(json.dumps(src_layout))
    for idx, layer in enumerate(staged["layers"]):
        rel_path = layer["image"]["path"]
        real_img = (src_dir / rel_path).resolve()
        if not real_img.exists():
            raise FileNotFoundError(f"Missing layer image {real_img} referenced by {skin_id}/layout.json")
        dst_name = f"{idx:02d}_{real_img.name}"
        dst_path = img_dir / dst_name
        shutil.copy2(real_img, dst_path)
        layer["image"]["path"] = f"images/{dst_name}"

    staged_manifest = stage_dir / "layout.json"
    staged_manifest.write_text(json.dumps(staged, indent=2, ensure_ascii=False), encoding="utf-8")
    return staged_manifest


def build_skin(client, skin_id):
    print(f"\n==================== RIGGING {skin_id} ====================", flush=True)
    t0 = time.time()
    layout_path = stage_layout_for_import(skin_id)

    proj_info = client.inspect("project")
    project_id = proj_info.get("project_id")
    state = proj_info["state"]

    print(f"[{skin_id}] Importing layout.json ...", flush=True)
    client.call_op(
        "project_import_layout",
        {
            "path": str(layout_path),
            "discard_unsaved": True,
            "project_id": project_id,
            "state": state,
            "request_id": unique_req_id(f"imp-{skin_id}"),
        },
    )
    proj_info = client.inspect("project")
    project_id = proj_info["project_id"]
    state = proj_info["state"]

    print(f"[{skin_id}] Running rig_generate (modern-full) ...", flush=True)
    client.call_op(
        "rig_generate",
        {
            "preset_group": "modern-full",
            "project_id": project_id,
            "state": state,
            "request_id": unique_req_id(f"gen-{skin_id}"),
        },
    )
    proj_info = client.inspect("project")
    state = proj_info["state"]

    # Follow official Steins;Gate Re:Boot E-mote logic:
    # 1. Pure unified 2.5D deformer + physics rig (NO bone-ripping skeleton_auto on draped jacket/coat sprites!)
    # 2. Native official Pose A (hanging) <-> Pose B (arms-crossed) switching via ParamArmPose!
    # 3. Real WebGL GPU face clipping masks (masked_by=[face]) + Multiply blending for blush/gloom/hair-shadow/tears!
    objs = collect_all_objects(client)
    mesh_by_name = {}
    for o in objs:
        tgt = o.get("target") or ""
        if tgt.startswith("mesh:"):
            mesh_by_name[o.get("name")] = (tgt.split("mesh:", 1)[1], o.get("parentId"))

    face_entry = mesh_by_name.get("face")
    if not face_entry:
        raise RuntimeError(f"[{skin_id}] Could not find 'face' mesh in objects! keys={list(mesh_by_name.keys())}")
    face_id = face_entry[0]

    mask_edits = []
    for lname, bmode in [
        ("facedetail blush", "Multiply"),
        ("facedetail gloom", "Multiply"),
        ("front hair shadow", None),
        ("facedetail tears", None),
    ]:
        if lname in mesh_by_name:
            mid = mesh_by_name[lname][0]
            ed = {"action": "static", "kind": "mesh", "id": mid, "masked_by": [face_id]}
            if bmode:
                ed["blend_mode"] = bmode
            mask_edits.append(ed)
            print(f"[{skin_id}] GPU mask: {lname} ({mid}) -> masked_by=[{face_id}] blend={bmode or 'keep'}", flush=True)

    for pname in ("topwear poseA-back", "topwear poseB-back", "topwear poseA-shirt", "topwear poseB-shirt", "topwear poseA-front", "topwear poseB-front"):
        if pname in mesh_by_name:
            print(f"[{skin_id}] Pose mesh: {pname} -> id={mesh_by_name[pname][0]} parent={mesh_by_name[pname][1]}", flush=True)

    if mask_edits:
        state = client.inspect("project")["state"]
        client.call_op("rig_edit_structure", {"state": state, "edits": mask_edits}, wait_ms=None)

    has_dual_pose = any(n in mesh_by_name for n in ("topwear poseA-front", "topwear poseB-front"))
    skeleton_summary = {
        "enabled": False,
        "mode": "emote_25d_dual_pose" if has_dual_pose else "emote_25d_unified",
        "bone_count": 0,
    }

    params = collect_all_parameters(client)
    pose_params = [p for p in params if p.get("id") in ("ParamPoseRelaxed", "ParamPoseCrossed", "ParamBlush", "ParamTears", "ParamSweat", "ParamGloom")]
    print(f"[{skin_id}] Total parameters: {len(params)} | key variants: {[(p.get('id'), p.get('min'), p.get('max'), p.get('default')) for p in pose_params]}", flush=True)

    model_dir = ROOT / "05_Live2D_Models" / skin_id
    runtime_dir = ROOT / "06_Runtime_Models" / skin_id
    app_models_root = ROOT / "07_Desktop_App/public/models"
    if (model_dir / "layout.4096").exists():
        shutil.rmtree(model_dir / "layout.4096", ignore_errors=True)
    model_dir.mkdir(parents=True, exist_ok=True)
    runtime_dir.mkdir(parents=True, exist_ok=True)
    app_models_root.mkdir(parents=True, exist_ok=True)

    state = client.inspect("project")["state"]

    print(f"[{skin_id}] Exporting moc3 -> {model_dir} ...", flush=True)
    moc_res = client.call_op(
        "project_export_target",
        {
            "target": "moc3",
            "output_directory": str(model_dir),
            "settings": {
                "physics": "true",
                "user_data": "true",
                "display_info": "true",
                "hidden_parts": "true",
                "hidden_meshes": "true",
            },
            "state": state,
            "request_id": unique_req_id(f"moc3-{skin_id}"),
        },
    )

    print(f"[{skin_id}] Exporting cmo3 -> {model_dir} ...", flush=True)
    cmo_res = client.call_op(
        "project_export_target",
        {
            "target": "cmo3",
            "output_directory": str(model_dir),
            "settings": {"clips": "true"},
            "state": state,
            "request_id": unique_req_id(f"cmo3-{skin_id}"),
        },
    )

    print(f"[{skin_id}] Exporting compressed p2lrt -> {runtime_dir} ...", flush=True)
    rt_res = client.call_op(
        "project_export_target",
        {
            "target": "p2lrt",
            "output_directory": str(runtime_dir),
            "settings": {"compress": "true"},
            "state": state,
            "request_id": unique_req_id(f"p2lrt-{skin_id}"),
        },
    )

    p2lrt_files = sorted(runtime_dir.glob("*.p2lrt"))
    if not p2lrt_files:
        raise RuntimeError(f"No .p2lrt exported in {runtime_dir}! res={rt_res}")
    newest = max(p2lrt_files, key=lambda p: p.stat().st_mtime)
    target_p2lrt = runtime_dir / f"{skin_id}.p2lrt"
    if newest != target_p2lrt:
        shutil.copy2(newest, target_p2lrt)
    shutil.copy2(target_p2lrt, app_models_root / f"{skin_id}.p2lrt")
    print(f"[{skin_id}] Copied {target_p2lrt.name} ({target_p2lrt.stat().st_size / 1e6:.2f} MB) -> {app_models_root}", flush=True)

    rig_manifest = {
        "skin_id": skin_id,
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "preset_group": "modern-full",
        "skeleton": skeleton_summary,
        "parameter_count": len(params),
        "parameters": params,
        "moc3_export": moc_res,
        "cmo3_export": cmo_res,
        "p2lrt_export": rt_res,
    }
    (model_dir / "rig_manifest.json").write_text(json.dumps(rig_manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{skin_id}] DONE in {time.time() - t0:.1f}s!", flush=True)
    return rig_manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--p2l-bin", help="Path to PSD2Live executable")
    parser.add_argument("--skin", help="Single skin id to rig")
    parser.add_argument("--classic", action="store_true", help="Rig all 8 upgraded classic skins (Skin_00..Skin_07)")
    parser.add_argument("--all-10", action="store_true", help="Rig all 10 skins (Skin_00..Skin_09)")
    args = parser.parse_args()

    p2l_bin = find_p2l_bin(args.p2l_bin)
    print(f"Using PSD2Live: {p2l_bin}", flush=True)
    if args.skin:
        skins = [args.skin]
    elif args.all_10:
        skins = ALL_SKINS
    elif args.classic:
        skins = CLASSIC_SKINS
    else:
        skins = REBOOT_SKINS

    client = P2LMcpClient(p2l_bin)
    client.start()
    try:
        for sid in skins:
            build_skin(client, sid)
    finally:
        client.stop()
        shutil.rmtree(STORE_DIR, ignore_errors=True)
        shutil.rmtree(STAGE_ROOT, ignore_errors=True)


if __name__ == "__main__":
    main()
