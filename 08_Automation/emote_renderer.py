import os, json, math
import numpy as np
from PIL import Image

BASE = os.environ.get('EMOTE_DIR', '.')

def eval_selectors(metadata, vars_in):
    v = dict(vars_in)
    for key in ('selectorControl', 'customSelectorList'):
        for sel in (metadata.get(key) or []):
            if not sel.get('enabled', 1):
                continue
            src_name = sel.get('label')
            src_val = v.get(src_name, 0.0)
            for opt in (sel.get('optionList') or []):
                opt_lbl = opt.get('label')
                if not opt_lbl:
                    continue
                lo = opt.get('lower', 0)
                hi = opt.get('upper', 0)
                if lo <= src_val <= hi:
                    v[opt_lbl] = opt.get('onValue', 0)
                else:
                    v[opt_lbl] = opt.get('offValue', 1)
    return v

def unpack_cw_alpha(cw):
    if cw is None:
        return 1.0
    u = int(cw) & 0xFFFFFFFF
    a = u & 0xFF
    return max(0.0, min(1.0, a / 128.0))

def interp_frame(frame_list, t):
    if not frame_list:
        return {}
    frames = [f for f in frame_list if isinstance(f, dict) and 'time' in f]
    if not frames:
        return {}
    frames.sort(key=lambda f: f['time'])

    f0 = None
    f1 = None
    for i, f in enumerate(frames):
        if f['time'] <= t + 1e-6:
            f0 = f
            f1 = frames[i + 1] if i + 1 < len(frames) else None
        else:
            if f0 is None:
                f0 = f
            break

    if f0 is None or f0.get('type') == 0:
        return {'_hidden': True}
    c0 = f0.get('content')
    if not isinstance(c0, dict):
        return {'_hidden': True}

    if f1 is None or abs(f0['time'] - t) < 1e-5 or f0.get('type') == 2 or not isinstance(f1.get('content'), dict):
        res = dict(c0)
        res['_alpha'] = unpack_cw_alpha(c0.get('cw')) * (float(c0.get('opa', 255)) / 255.0 if c0.get('opa') is not None else 1.0)
        return res

    c1 = f1['content']
    dt = f1['time'] - f0['time']
    alpha = max(0.0, min(1.0, (t - f0['time']) / dt if dt > 1e-6 else 0.0))

    res = dict(c0)
    for k in ('angle', 'zx', 'zy', 'ox', 'oy'):
        v0 = c0.get(k); v1 = c1.get(k)
        if v0 is not None or v1 is not None:
            default = 1.0 if k in ('zx', 'zy') else 0.0
            a0 = float(default if v0 is None else v0)
            a1 = float(default if v1 is None else v1)
            res[k] = a0 + (a1 - a0) * alpha

    a0 = unpack_cw_alpha(c0.get('cw')) * (float(c0.get('opa', 255)) / 255.0 if c0.get('opa') is not None else 1.0)
    a1 = unpack_cw_alpha(c1.get('cw')) * (float(c1.get('opa', 255)) / 255.0 if c1.get('opa') is not None else 1.0)
    res['_alpha'] = a0 + (a1 - a0) * alpha

    co0 = c0.get('coord'); co1 = c1.get('coord')
    if co0 is not None or co1 is not None:
        p0 = [float(x) for x in (co0 or [0, 0, 0])]
        p1 = [float(x) for x in (co1 or [0, 0, 0])]
        while len(p0) < 3: p0.append(0.0)
        while len(p1) < 3: p1.append(0.0)
        res['coord'] = [p0[i] + (p1[i] - p0[i]) * alpha for i in range(3)]
    return res

def param_to_time(motion, param_idx, vars_dict):
    if param_idx is None:
        return 0.0
    params = motion.get('parameter') or []
    if param_idx < 0 or param_idx >= len(params):
        return 0.0
    p = params[param_idx]
    pid = p.get('id')
    val = float(vars_dict.get(pid, 0.0))
    rb = float(p.get('rangeBegin', 0.0))
    re = float(p.get('rangeEnd', 1.0))
    div = float(p.get('division', 1.0))
    if abs(re - rb) < 1e-9:
        return 0.0
    val = max(min(val, max(rb, re)), min(rb, re))
    return (val - rb) / (re - rb) * div

def compose_mat(m_parent, coord, angle_deg, zx, zy):
    tx, ty = float(coord[0]), float(coord[1])
    rad = math.radians(angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    m_loc = np.array([
        [c * zx, -s * zy, tx],
        [s * zx,  c * zy, ty],
        [0.0,     0.0,    1.0]
    ], dtype=np.float64)
    return m_parent @ m_loc

class EmoteEvaluator:
    def __init__(self, json_path, tex_dir):
        self.d = json.load(open(json_path, encoding='utf-8'))
        self.tex_dir = tex_dir
        self.tex_cache = {}
        self.sources = self.d.get('source', {})
        self.objects = self.d.get('object', {})

    def get_tex(self, src_name):
        if src_name not in self.tex_cache:
            p = os.path.join(self.tex_dir, f'{src_name}-texture.png')
            self.tex_cache[src_name] = Image.open(p).convert('RGBA')
        return self.tex_cache[src_name]

    def collect_draws(self, vars_in):
        vars_dict = eval_selectors(self.d.get('metadata', {}), vars_in)
        draws = []
        self._eval_motion('all_parts', '全体構造', np.eye(3), 0.0, 1.0, vars_dict, '', draws, depth=0)
        return draws, vars_dict

    def _eval_motion(self, obj_name, mot_name, mat, z, opa, vars_dict, path, draws, depth=0):
        if depth > 14 or opa <= 0.005:
            return
        obj = self.objects.get(obj_name)
        if not obj:
            return
        mot = obj.get('motion', {}).get(mot_name)
        if not mot:
            return
        for lyr in (mot.get('layer') or []):
            self._eval_node(mot, lyr, mat, z, opa, vars_dict, f'{path}/{obj_name}.{mot_name}', draws, depth)

    def _eval_node(self, mot, node, parent_mat, parent_z, parent_opa, vars_dict, path, draws, depth):
        lbl = node.get('label') or ''
        cur_path = f'{path}/{lbl}'
        pidx = node.get('parameterize')
        t = param_to_time(mot, pidx, vars_dict)
        st = interp_frame(node.get('frameList'), t)
        if st.get('_hidden'):
            return

        coord = st.get('coord') or [0.0, 0.0, 0.0]
        cz = float(coord[2]) if len(coord) >= 3 else 0.0
        cur_z = parent_z + cz

        angle = float(st.get('angle', 0.0) or 0.0)
        zx = float(st.get('zx', 1.0) if st.get('zx') is not None else 1.0)
        zy = float(st.get('zy', 1.0) if st.get('zy') is not None else 1.0)
        cur_opa = parent_opa * st.get('_alpha', 1.0)
        if cur_opa <= 0.005:
            return

        cur_mat = compose_mat(parent_mat, coord, angle, zx, zy)
        stencil_type = node.get('stencilType', 0)

        src = st.get('src')
        icon = st.get('icon')
        bm = st.get('bm', 0) or 0

        if src in self.sources and icon:
            meta = self.sources[src]['icon'].get(icon)
            if meta and meta.get('width', 0) > 0 and meta.get('height', 0) > 0:
                draws.append({
                    'path': cur_path,
                    'label': lbl,
                    'src': src,
                    'icon': icon,
                    'mat': cur_mat.copy(),
                    'z': cur_z,
                    'opa': cur_opa,
                    'bm': bm,
                    'stencilType': stencil_type,
                    'meta': meta,
                    'order': len(draws),
                })
        elif src in self.objects and icon:
            self._eval_motion(src, icon, cur_mat, cur_z, cur_opa, vars_dict, cur_path, draws, depth + 1)

        for ch in (node.get('children') or []):
            self._eval_node(mot, ch, cur_mat, cur_z, cur_opa, vars_dict, cur_path, draws, depth)

    def render(self, draws, canvas_w=2400, canvas_h=5000, origin_x=1200, origin_y=700, skip_eff=True, filter_fn=None, z_ascending=True):
        canvas = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
        if z_ascending:
            ordered = sorted(draws, key=lambda it: (it['z'], it['order']))
        else:
            ordered = sorted(draws, key=lambda it: (-it['z'], -it['order']))
        for item in ordered:
            if filter_fn and not filter_fn(item):
                continue
            w = int(round(item['meta']['width']))
            h = int(round(item['meta']['height']))
            if skip_eff and ('eff_' in item['path'] or 'add_mask' in item['path'] or item['stencilType'] != 0):
                continue
            # Skip full-screen glow/halftone overlay
            if skip_eff and w > 1200 and h > 1600 and item['src'] in ('tex#002', 'tex#003'):
                continue
            lf = int(round(item['meta']['left']))
            tp = int(round(item['meta']['top']))
            ox = float(item['meta'].get('originX', w / 2.0))
            oy = float(item['meta'].get('originY', h / 2.0))

            tex = self.get_tex(item['src'])
            crop = tex.crop((lf, tp, lf + w, tp + h))
            if item['opa'] < 0.999:
                arr = np.array(crop, dtype=np.float32)
                arr[:, :, 3] *= item['opa']
                crop = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')

            M = item['mat']
            sx = math.hypot(M[0, 0], M[1, 0])
            sy = math.hypot(M[0, 1], M[1, 1])
            rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
            tx = M[0, 2] + origin_x
            ty = M[1, 2] + origin_y

            if abs(rot) < 0.05 and abs(sx - 1.0) < 0.01 and abs(sy - 1.0) < 0.01:
                px = int(round(tx - ox))
                py = int(round(ty - oy))
                canvas.alpha_composite(crop, (px, py))
            else:
                corners_loc = np.array([
                    [-ox, -oy, 1.0],
                    [w - ox, -oy, 1.0],
                    [w - ox, h - oy, 1.0],
                    [-ox, h - oy, 1.0],
                ]).T
                corners_w = M @ corners_loc
                xs = corners_w[0] + origin_x
                ys = corners_w[1] + origin_y
                x0 = max(0, int(math.floor(xs.min())) - 1)
                y0 = max(0, int(math.floor(ys.min())) - 1)
                x1 = min(canvas_w, int(math.ceil(xs.max())) + 1)
                y1 = min(canvas_h, int(math.ceil(ys.max())) + 1)
                if x1 <= x0 or y1 <= y0:
                    continue
                bw, bh = x1 - x0, y1 - y0
                T_dst = np.array([[1, 0, x0 - origin_x], [0, 1, y0 - origin_y], [0, 0, 1]], dtype=np.float64)
                T_src = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1]], dtype=np.float64)
                try:
                    inv = T_src @ np.linalg.inv(M) @ T_dst
                except np.linalg.LinAlgError:
                    continue
                coeffs = (inv[0, 0], inv[0, 1], inv[0, 2], inv[1, 0], inv[1, 1], inv[1, 2])
                warped = crop.transform((bw, bh), Image.AFFINE, coeffs, resample=Image.BICUBIC)
                canvas.alpha_composite(warped, (x0, y0))
        return canvas

if __name__ == '__main__':
    for tag, sub, jname in [
        ('ab', 'ab_decomp', 'kurisu_ab.decompressed.json'),
        ('ab_labcoat', 'ab_labcoat_decomp', 'kurisu_ab_labcoat.decompressed.json'),
    ]:
        ev = EmoteEvaluator(
            os.path.join(BASE, sub, jname),
            os.path.join(BASE, sub, jname.replace('.json', ''))
        )
        draws, vdict = ev.collect_draws({'arm_type': 0, 'face_cheek': 0})
        print(f'=== {tag} poseA: {len(draws)} visible draw items ===')
        if tag == 'ab':
            for it in sorted(draws, key=lambda x: (x['z'], x['order'])):
                p = it['path']
                print(f"  z={it['z']:7.1f} ord={it['order']:3d} bm={it['bm']} opa={it['opa']:.2f} {it['src']}/{it['icon']} {it['meta']['width']}x{it['meta']['height']} {p[-60:]}")
        img = ev.render(draws, canvas_w=2400, canvas_h=5000, origin_x=1200, origin_y=700, z_ascending=True)
        bbox = img.getbbox()
        print(f'  full bbox: {bbox}, size={(bbox[2]-bbox[0], bbox[3]-bbox[1]) if bbox else None}')
        if bbox:
            cropped = img.crop(bbox)
            bg = Image.new('RGBA', cropped.size, (34, 38, 46, 255))
            bg.alpha_composite(cropped)
            sc = min(1400 / bg.width, 1600 / bg.height, 1.0)
            bg.resize((int(bg.width * sc), int(bg.height * sc)), Image.LANCZOS).convert('RGB').save(
                os.path.join(BASE, f'assembled_v3_{tag}.png')
            )
            head_crop = bg.crop((max(0, (bg.width - 900)//2), 0, min(bg.width, (bg.width + 900)//2), min(bg.height, 950)))
            head_crop.convert('RGB').save(os.path.join(BASE, f'assembled_v3_{tag}_head.png'))
            print(f'  Saved assembled_v3_{tag}.png & _head.png')
