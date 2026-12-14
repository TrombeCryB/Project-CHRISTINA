#!/usr/bin/env python3
"""
Project CHRISTINA — Headless PSD2Live MCP Rigging & Export Pipeline
Imports native-resolution layout.json (preserving 1024x1024 HD head & face-clipped
ParamBlush/ParamTears/ParamSweat variants), runs modern-full rig generation +
skeleton_auto articulated arm/leg/torso armature baking, and exports
.moc3, .cmo3, and compressed .p2lrt runtime bundles for all 8 skins.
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

ROOT = Path("/Users/trombe/kurisudesktoppet/Project_CHRISTINA")
P2L_BIN = ROOT / "08_Automation/tools/PSD2Live.app/Contents/MacOS/PSD2Live"
STORE_DIR = ROOT / "08_Automation/p2l_mcp_store"
ALL_SKINS = [
    "Skin_00_Default",
    "Skin_01_LabCoat",
    "Skin_02_Maid",
    "Skin_03_Swimsuit",
    "Skin_04_Winter",
    "Skin_05_SERN",
    "Skin_06_Pajamas",
    "Skin_07_EveningDress",
]


class P2LMcpClient:
    def __init__(self, port=23885):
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
                str(P2L_BIN),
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
        for _ in range(60):
            try:
                _, self.sid = self._rpc(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2025-03-26",
                            "capabilities": {},
                            "clientInfo": {"name": "christina-rig-pipeline", "version": "2.0"},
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
        with self.opener.open(req, timeout=45) as resp:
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
        # Poll job if non-terminal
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


def stage_layout_for_import(skin_id):
    """Create a self-contained layout manifest inside a staging directory (zero ../ paths) using fast hardlinks."""
    src_dir = ROOT / "03_RGBA_Layers" / skin_id
    src_layout = json.loads((src_dir / "layout.json").read_text())
    stage_dir = ROOT / "08_Automation/p2l_mcp_stage" / skin_id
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
        try:
            os.link(real_img, dst_path)
        except OSError:
            shutil.copy2(real_img, dst_path)
        layer["image"]["path"] = f"images/{dst_name}"

    staged_manifest = stage_dir / "layout.json"
    staged_manifest.write_text(json.dumps(staged, indent=2, ensure_ascii=False))
    return staged_manifest


def build_skin(client, skin_id, enable_skeleton=True):
    print(f"\n==================== RIGGING {skin_id} ====================")
    t0 = time.time()
    layout_path = stage_layout_for_import(skin_id)

    # 1. Inspect current project/state token
    proj_info = client.inspect("project")
    project_id = proj_info.get("project_id")
    state = proj_info["state"]

    # 2. Import native layout.json (preserves 1024x1024 HD head + variant toggles ParamBlush/ParamTears/ParamSweat!)
    print(f"[{skin_id}] Importing layout.json ...")
    imp_res = client.call_op(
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
    print(f"[{skin_id}] Imported -> project_id={project_id}")

    # 3. Generate full rig (modern-full: high-detail meshes, body/head/eye/mouth/physics + variant toggles!)
    print(f"[{skin_id}] Running rig_generate (modern-full) ...")
    gen_res = client.call_op(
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

    # 4. Run skeleton_auto + skeleton_enable so real articulated arm, leg & torso bones are generated!
    skeleton_summary = None
    if enable_skeleton:
        print(f"[{skin_id}] Inferring articulated armature via skeleton_auto ...")
        try:
            sk_res = client.call_op(
                "skeleton_auto",
                {
                    "project_id": project_id,
                    "state": state,
                    "request_id": unique_req_id(f"skauto-{skin_id}"),
                },
                wait_ms=None,
            )
            state = sk_res.get("state") or client.inspect("project")["state"]

            # Ensure skeleton is explicitly enabled!
            en_res = client.call_op(
                "skeleton_enable",
                {
                    "enabled": True,
                    "project_id": project_id,
                    "state": state,
                    "request_id": unique_req_id(f"sken-{skin_id}"),
                },
                wait_ms=None,
            )
            state = en_res.get("state") or client.inspect("project")["state"]

            sk_get = client.tool("skeleton", {"op": "get", "request": {}})
            spec = sk_get.get("data", {}).get("spec", {})
            bones = spec.get("bones", [])
            bindings = spec.get("bindings", [])
            skeleton_summary = {
                "enabled": spec.get("enabled"),
                "bone_count": len(bones),
                "binding_count": len(bindings),
                "bones": [{"id": b.get("id"), "name": b.get("name"), "parent": b.get("parentId") or b.get("parent_id")} for b in bones],
            }
            print(f"[{skin_id}] Skeleton enabled={spec.get('enabled')}, bones={len(bones)}, bindings={len(bindings)}")
            for b in bones:
                print(f"    bone: {b.get('id')} ({b.get('name')}) parent={b.get('parentId') or b.get('parent_id')}")
        except Exception as e:
            print(f"[{skin_id}] WARNING: skeleton_auto/enable failed ({e}), continuing with deformer rig!")

    # 5. Inspect ALL generated parameters (body, arms, legs, blush, tears, sweat, eyes, mouth!)
    params = collect_all_parameters(client)
    print(f"[{skin_id}] Total parameters: {len(params)}")
    interesting = [
        p
        for p in params
        if any(
            k in (p.get("id") or "").lower()
            for k in ("blush", "tear", "sweat", "gloom", "cheek", "arm", "leg", "hand", "foot", "thigh", "calf", "body", "bone", "sk_", "shoulder", "elbow", "knee", "hip", "spine", "waist")
        )
    ]
    for p in interesting:
        print(f"    param: {p.get('id')} [{p.get('min')} .. {p.get('max')}] default={p.get('default')}")

    # 6. Export moc3, cmo3, and compressed p2lrt!
    model_dir = ROOT / "05_Live2D_Models" / skin_id
    runtime_dir = ROOT / "06_Runtime_Models" / skin_id
    app_models_root = ROOT / "07_Desktop_App/public/models"
    model_dir.mkdir(parents=True, exist_ok=True)
    runtime_dir.mkdir(parents=True, exist_ok=True)
    app_models_root.mkdir(parents=True, exist_ok=True)

    proj_info = client.inspect("project")
    state = proj_info["state"]

    print(f"[{skin_id}] Exporting moc3 -> {model_dir} ...")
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

    print(f"[{skin_id}] Exporting cmo3 -> {model_dir} ...")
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

    print(f"[{skin_id}] Exporting p2lrt (compressed) -> {runtime_dir} ...")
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

    # Normalize exported p2lrt filename to <skin_id>.p2lrt so desktop app loads it deterministically!
    p2lrt_files = sorted(runtime_dir.glob("*.p2lrt"))
    target_p2lrt = runtime_dir / f"{skin_id}.p2lrt"
    if p2lrt_files:
        newest = max(p2lrt_files, key=lambda p: p.stat().st_mtime)
        if newest != target_p2lrt:
            shutil.copy2(newest, target_p2lrt)
        shutil.copy2(target_p2lrt, app_models_root / f"{skin_id}.p2lrt")
        print(f"[{skin_id}] Copied {target_p2lrt.name} ({target_p2lrt.stat().st_size / 1e6:.2f} MB) -> {app_models_root}")
    else:
        raise RuntimeError(f"No .p2lrt exported in {runtime_dir}! res={rt_res}")

    # Save rig manifest for Desktop App & QA audit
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
    (model_dir / "rig_manifest.json").write_text(json.dumps(rig_manifest, indent=2, ensure_ascii=False))
    print(f"[{skin_id}] DONE in {time.time() - t0:.1f}s!")
    return rig_manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skin", help="Build a single skin (e.g., Skin_00_Default)")
    parser.add_argument("--all", action="store_true", help="Build all 8 skins")
    parser.add_argument("--no-skeleton", action="store_true", help="Skip skeleton_auto")
    args = parser.parse_args()

    skins = [args.skin] if args.skin else (ALL_SKINS if args.all else ["Skin_00_Default"])
    client = P2LMcpClient()
    client.start()
    try:
        for sid in skins:
            build_skin(client, sid, enable_skeleton=not args.no_skeleton)
    finally:
        client.stop()
        shutil.rmtree(STORE_DIR, ignore_errors=True)
        shutil.rmtree(ROOT / "08_Automation/p2l_mcp_stage", ignore_errors=True)


if __name__ == "__main__":
    main()
